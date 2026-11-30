"""Stage 8: packaging inputs (spec, installer script, build script, icon, version) and a simulated frozen run."""

import pathlib
import re
import shutil
import struct
import sys
import tempfile
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
import _qt_stub  # noqa: E402

_qt_stub.install()

from app.core.constants import APP_NAME, APP_VERSION  # noqa: E402

SPEC = (ROOT / "packaging/pashtotype.spec").read_text(encoding="utf-8")
ISS = (ROOT / "packaging/installer.iss").read_text(encoding="utf-8")
BAT = (ROOT / "packaging/build_windows.bat").read_text(encoding="utf-8")
DATAS = re.findall(
    r'\(str\(root((?: / "[^"]+")+)\), "([^"]+)"\)', SPEC
)  # [(' / "app" / "resources"', 'app/resources'), ...]


def _src(parts):
    return ROOT.joinpath(*re.findall(r'"([^"]+)"', parts))


def test_version_is_semantic_and_the_installer_script_uses_the_same_one():
    assert re.fullmatch(r"\d+\.\d+\.\d+(-[\w.]+)?", APP_VERSION)
    assert (
        re.search(rf'#define AppVersion "{re.escape(APP_VERSION)}"', ISS)
        and f'#define AppName "{APP_NAME}"' in ISS
    )


def test_installer_identity_is_unique_and_its_inputs_exist():
    m = re.search(r"AppId=\{\{([0-9A-F-]{36})\}", ISS)
    assert m and str(uuid.UUID(m.group(1))).upper() == m.group(
        1
    )  # a real GUID, escaped the way Inno Setup wants
    for rel in re.findall(r'(?:SetupIconFile|Source)=?:? ?"?\.\.\\([^"\r\n;*]+)', ISS):
        target = rel.replace("\\", "/").split("*")[0].rstrip("/")
        assert (
            target.startswith("dist/") or (ROOT / target).exists()
        ), target  # dist/ is produced by the build
    assert "PrivilegesRequired=lowest" in ISS and "ChabokNevis-Pashto-Setup-" in ISS


def test_spec_bundles_everything_the_application_reads_at_run_time():
    assert {dest for _, dest in DATAS} == {
        "content",
        "app/resources",
        "app/i18n/locales",
    }
    for parts, dest in DATAS:
        assert _src(parts).is_dir(), dest
    assert (
        'name="ChabokNevis Pashto"' in SPEC
        and "console=False" in SPEC
        and "pashtotype.ico" in SPEC
    )
    assert (ROOT / "app/resources/icons/pashtotype.ico").exists()


def test_icon_is_a_real_multi_size_ico():
    data = (ROOT / "app/resources/icons/pashtotype.ico").read_bytes()
    reserved, kind, count = struct.unpack("<HHH", data[:6])
    assert (reserved, kind) == (0, 1) and count >= 6
    sizes = {(data[6 + 16 * i] or 256) for i in range(count)}  # width byte 0 means 256
    assert {16, 32, 48, 256} <= sizes


def test_build_script_runs_tests_content_check_and_the_spec_in_that_order():
    steps = [
        BAT.index(x)
        for x in ("pytest", "lint_content.py", "pyinstaller", "Compress-Archive")
    ]
    assert (
        steps == sorted(steps)
        and "packaging\\pashtotype.spec" in BAT
        and "ISCC" in BAT
        and "BUILD FAILED" in BAT
    )
    assert (ROOT / "requirements.txt").exists() and (
        ROOT / "requirements-dev.txt"
    ).exists()


def test_runtime_requirements_are_minimal_and_dev_tools_are_separate():
    runtime = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    dev = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
    assert (
        "PySide6" in runtime
        and "pytest" not in runtime
        and "pyinstaller" not in runtime
    )
    assert "pytest" in dev and "pyinstaller" in dev


def test_the_application_runs_from_a_bundle_laid_out_exactly_like_the_spec_says():
    """Copies the data into a temporary 'bundle' following the spec, pretends to be a frozen app, and loads everything."""
    from app.core.config import base_dir, content_path, resource_path

    with tempfile.TemporaryDirectory() as tmp:
        for parts, dest in DATAS:
            shutil.copytree(_src(parts), pathlib.Path(tmp) / dest)
        sys.frozen, sys._MEIPASS = True, tmp
        try:
            assert base_dir() == pathlib.Path(tmp)
            from app.core.layouts import load_layouts
            from app.i18n.translator import Translator
            from app.services.content_service import ContentService

            layouts = load_layouts()
            assert (
                list(layouts) == ["pashto_afghanistan"]
                and len(layouts["pashto_afghanistan"].keys) == 47
            )
            codes = [c for c, _ in Translator().available()]
            assert codes == ["en", "fa_AF", "ps"]
            lessons = ContentService(
                type("S", (), {"get": lambda self, k: None})()
            ).lessons()
            assert len(lessons) == 37 and content_path("pashto", "pool.json").exists()
            assert (
                resource_path("icons", "pashtotype.ico").exists()
                and resource_path("fonts").is_dir()
            )
        finally:
            del sys.frozen
            del sys._MEIPASS


def test_the_data_folder_is_outside_the_installation_so_updates_and_uninstalls_keep_progress():
    import os
    from app.core.config import user_data_dir

    old = os.environ.get("APPDATA")
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["APPDATA"] = tmp
        try:
            assert user_data_dir() == pathlib.Path(tmp) / "PashtoType"
        finally:
            if old is None:
                os.environ.pop("APPDATA")
            else:
                os.environ["APPDATA"] = old
    assert "NOT removed" in ISS
