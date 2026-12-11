; Inno Setup 6 script: per-user install, no admin rights needed. Same approach as BatteryBar.
#define AppVersion "0.3.0"

[Setup]
AppId={{B3D6A1E4-5C2F-4A8B-9E71-0D4C6F2A9E53}
AppName=MouseScope
AppVersion={#AppVersion}
AppPublisher=MouseScope
DefaultDirName={localappdata}\Programs\MouseScope
DefaultGroupName=MouseScope
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=MouseScope-Setup
SetupIconFile=..\assets\mousescope.ico
UninstallDisplayIcon={app}\MouseScope.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\MouseScope\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{autoprograms}\MouseScope"; Filename: "{app}\MouseScope.exe"
Name: "{autodesktop}\MouseScope"; Filename: "{app}\MouseScope.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\MouseScope.exe"; Description: "Open MouseScope"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM MouseScope.exe /F"; Flags: runhidden; RunOnceId: "StopMouseScope"
