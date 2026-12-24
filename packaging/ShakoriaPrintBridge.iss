; Inno Setup 6 Script for Shakoria Print Bridge Desktop Edition
#define MyAppName "Shakoria Print Bridge"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Shakoria Dawa Khana"
#define MyAppExeName "ShakoriaPrintBridge.exe"

[Setup]
AppId={{8D4F6E2A-9B3C-4E12-A7C1-5F3E2A91B401}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Programs\ShakoriaPrintBridge
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist\installer
OutputBaseFilename=ShakoriaPrintBridge-Setup
SetupIconFile=shakoria.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/normal
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "Start Shakoria Print Bridge automatically when Windows starts"; GroupDescription: "Background Operation:"
Name: "firewall"; Description: "Allow private-network printing on port 9100 (for Shop Wi-Fi mobile POS)"; GroupDescription: "Network & Firewall:"

[Files]
Source: "..\dist\ShakoriaPrintBridge\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "ShakoriaPrintBridge"; ValueData: """{app}\{#MyAppExeName}"" --minimized"; Flags: uninsdeletevalue; Tasks: autostart

[Run]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -Command ""if (-not (Get-NetFirewallRule -DisplayName 'Shakoria Print Bridge' -ErrorAction SilentlyContinue)) {{ New-NetFirewallRule -DisplayName 'Shakoria Print Bridge' -Direction Inbound -Protocol TCP -LocalPort 9100 -Action Allow -Profile Private }}"""; Flags: runhidden waituntilterminated; Tasks: firewall
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent

[UninstallRun]
Filename: "taskkill.exe"; Parameters: "/F /IM ShakoriaPrintBridgeBackend.exe"; Flags: runhidden; RunOnceId: "KillBackend"
Filename: "taskkill.exe"; Parameters: "/F /IM ShakoriaPrintBridge.exe"; Flags: runhidden; RunOnceId: "KillGui"
