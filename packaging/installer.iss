; Inno Setup script for PashtoType (https://jrsoftware.org/isinfo.php). Build the app first (packaging\build_windows.bat), then compile this file.
; The user's progress lives in %APPDATA%\PashtoType and is deliberately NOT removed by the uninstaller.
#define AppName "PashtoType"
#define AppVersion "0.9.0"
#define AppExe "PashtoType.exe"

[Setup]
; AppId is unique to PashtoType; never reuse it for another application, never change it between releases
AppId={{A8E5F943-E65C-4D02-A20D-E513F72669AA}
AppName={#AppName}
AppVersion={#AppVersion}
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\dist\installer
OutputBaseFilename=PashtoType-Setup-{#AppVersion}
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
Source: "..\dist\PashtoType\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Start {#AppName}"; Flags: nowait postinstall skipifsilent
