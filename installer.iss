[Setup]
AppName=Crosshair Overlay
AppVersion=1.0
DefaultDirName={pf}\CrosshairOverlay
DefaultGroupName=Crosshair Overlay
OutputDir=.
OutputBaseFilename=CrosshairInstaller
Compression=lzma
SolidCompression=yes

[Files]
Source: "dist\main.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Crosshair Overlay"; Filename: "{app}\main.exe"
Name: "{commondesktop}\Crosshair Overlay"; Filename: "{app}\main.exe"

[Run]
Filename: "{app}\main.exe"; Description: "Launch Crosshair Overlay"; Flags: nowait postinstall skipifsilent