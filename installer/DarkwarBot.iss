#define MyAppName "Darkwar Zombie Auto-Bot"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "jirawatp058"
#define MyAppURL "https://github.com/jirawatp058/bot-darkwar-survival"
#define MyAppExeName "DarkwarBot.exe"

[Setup]
AppId={{8E7C4E91-9A2E-4D62-A4F1-5B9B3F22D1C8}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
; Install under %LOCALAPPDATA% so no Admin rights are required and git pull / pip install work cleanly
DefaultDirName={localappdata}\DarkwarZombieBot
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=DarkwarBot-Setup
SetupIconFile=..\images\app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Includes runtime\python, runtime\mingit, app, and DarkwarBot.exe
Source: "..\build\stage\*"; DestDir: "{app}"; Excludes: "app\.git,app\.git\*"; Flags: ignoreversion recursesubdirs createallsubdirs
; Explicitly include .git directory so Git Pull auto-update works immediately after offline installation
Source: "..\build\stage\app\.git\*"; DestDir: "{app}\app\.git"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
