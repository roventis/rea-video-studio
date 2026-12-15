; Inno Setup script for rea-video Studio. No WebView2 prerequisite, ever.
#define AppName "rea-video Studio"
#define AppVersion "0.2.0"
#define AppExe "rea-video-studio.exe"

[Setup]
AppId={{644CA72E-93C0-42CB-973D-574159ABB4A7}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=rea-video Studio contributors
DefaultDirName={autopf}\{#AppName}
DefaultGroupName={#AppName}
OutputDir=..\dist
OutputBaseFilename=rea-video-studio-setup
SetupIconFile=..\src\assets\app.ico
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
UninstallDisplayIcon={app}\{#AppExe}

[Files]
Source: "..\dist\{#AppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Run]
Filename: "{app}\{#AppExe}"; Description: "Launch {#AppName}"; Flags: nowait postinstall skipifsilent
