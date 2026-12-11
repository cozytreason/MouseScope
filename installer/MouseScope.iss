; Inno Setup 6 script for MouseScope: per-user install, no admin rights needed.
; Built by GitHub Actions (or build.bat). The version comes from src/mousescope/__init__.py:
;   ISCC /DAppVersion=0.3.0 installer\MouseScope.iss
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "MouseScope"
#define AppExe "MouseScope.exe"
#define AppUrl "https://github.com/cozytreason/MouseScope"

[Setup]
AppId={{B3D6A1E4-5C2F-4A8B-9E71-0D4C6F2A9E53}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=cozytreason
AppPublisherURL={#AppUrl}
AppSupportURL={#AppUrl}/issues
AppUpdatesURL={#AppUrl}/releases/latest
AppCopyright=Copyright (c) 2026 cozytreason
VersionInfoVersion={#AppVersion}
VersionInfoProductName={#AppName}
VersionInfoDescription={#AppName} installer
DefaultDirName={localappdata}\Programs\{#AppName}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
LicenseFile=..\LICENSE
OutputDir=..\dist
OutputBaseFilename=MouseScope-Setup
SetupIconFile=..\assets\mousescope.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
WizardImageFile=..\assets\installer-side.bmp,..\assets\installer-side@2x.bmp
WizardSmallImageFile=..\assets\installer-small.bmp,..\assets\installer-small@2x.bmp
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\MouseScope\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "..\THIRD-PARTY-NOTICES.md"; DestDir: "{app}"; DestName: "THIRD-PARTY-NOTICES.txt"; Flags: ignoreversion

; Start menu folder: MouseScope, a link to the project page, and the uninstaller.
[INI]
Filename: "{group}\MouseScope on GitHub.url"; Section: "InternetShortcut"; Key: "URL"; String: "{#AppUrl}"

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"; Comment: "Measure what Windows receives from your mouse"
Name: "{group}\Uninstall {#AppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "Open MouseScope"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C taskkill /IM {#AppExe} /F"; Flags: runhidden; RunOnceId: "StopMouseScope"

[UninstallDelete]
Type: files; Name: "{group}\MouseScope on GitHub.url"
