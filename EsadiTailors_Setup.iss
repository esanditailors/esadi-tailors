; Inno Setup script for Esadi Tailors
; First run BUILD_WINDOWS_EXE.bat, then compile this file using Inno Setup.
#define MyAppName "Esadi Tailors Modern Live Pro"
#define MyAppVersion "1.0"
#define MyAppPublisher "Esadi Tailors"
#define MyAppExeName "EsadiTailors.exe"

[Setup]
AppId={{2B46027E-8F4C-4F1C-9C8D-ESADITAILORS}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Esadi Tailors
DefaultGroupName=Esadi Tailors
OutputDir=installer_output
OutputBaseFilename=Esadi_Tailors_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Files]
Source: "dist\EsadiTailors\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "START_SYSTEM_AND_TV_SECOND_DISPLAY.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "START_SYSTEM_AND_TV_SECOND_DISPLAY.ps1"; DestDir: "{app}"; Flags: ignoreversion
Source: "INSTALL_SECOND_DISPLAY_AUTO_STARTUP.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "REMOVE_SECOND_DISPLAY_AUTO_STARTUP.bat"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Esadi Tailors"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Start System and TV"; Filename: "{app}\START_SYSTEM_AND_TV_SECOND_DISPLAY.bat"
Name: "{commondesktop}\Esadi Tailors"; Filename: "{app}\START_SYSTEM_AND_TV_SECOND_DISPLAY.bat"

[Run]
Filename: "{app}\START_SYSTEM_AND_TV_SECOND_DISPLAY.bat"; Description: "Start Esadi Tailors now"; Flags: nowait postinstall skipifsilent
