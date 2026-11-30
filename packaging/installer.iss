#define AppName "ChabokNevis Pashto"
#define AppVersion "1.0.0"
#define AppExe "ChabokNevis Pashto.exe"

[Setup]
AppId={{A8E5F943-E65C-4D02-A20D-E513F72669AA}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\dist\installer
OutputBaseFilename=ChabokNevis-Pashto-Setup-{#AppVersion}
SetupIconFile=..\app\resources\icons\pashtotype.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\ChabokNevis Pashto\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

; User progress and database in %APPDATA%\PashtoType are intentionally NOT removed during uninstall.

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent