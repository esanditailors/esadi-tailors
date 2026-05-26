param(
    [int]$TvPosX = 1920,
    [int]$TvPosY = 0,
    [int]$TvWidth = 1920,
    [int]$TvHeight = 1080
)

$ProjectDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectDir
$env:ESADI_DB_PATH = Join-Path $env:LOCALAPPDATA "EsadiTailors\esadi_tailors.db"
$sharedDir = Split-Path -Parent $env:ESADI_DB_PATH
if (!(Test-Path $sharedDir)) { New-Item -ItemType Directory -Path $sharedDir | Out-Null }
if (!(Test-Path $env:ESADI_DB_PATH) -and (Test-Path (Join-Path $ProjectDir "esadi_tailors.db"))) {
    Copy-Item (Join-Path $ProjectDir "esadi_tailors.db") $env:ESADI_DB_PATH -Force
}

# Stop old local server on port 5000
try {
    $lines = netstat -ano | Select-String ":5000" | Select-String "LISTENING"
    foreach ($line in $lines) {
        $pidText = ($line -split "\s+")[-1]
        if ($pidText -match "^\d+$") { Stop-Process -Id ([int]$pidText) -Force -ErrorAction SilentlyContinue }
    }
} catch {}

python -m pip show waitress *> $null
if ($LASTEXITCODE -ne 0) { python -m pip install waitress }

Start-Process -WindowStyle Minimized -FilePath "cmd.exe" -ArgumentList "/c cd /d `"$ProjectDir`" && set ESADI_DB_PATH=$env:ESADI_DB_PATH&& python -m waitress --host=0.0.0.0 --port=5000 app:app"
Start-Sleep -Seconds 7

$systemUrl = "http://127.0.0.1:5000/login?nocache=$(Get-Random)"
$tvUrl = "http://127.0.0.1:5000/tv-auto?nocache=$(Get-Random)"
$chromeCandidates = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:ProgramFiles\Microsoft\Edge\Application\msedge.exe",
    "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
)
$browser = $chromeCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1

$sysProfile = Join-Path $env:LOCALAPPDATA "EsadiTailorsSystemProfile"
$tvProfile = Join-Path $env:LOCALAPPDATA "EsadiTailorsTVProfile"

if ($browser) {
    Start-Process $browser -ArgumentList "--new-window --user-data-dir=`"$sysProfile`" --window-position=40,40 --window-size=1280,900 --disable-application-cache $systemUrl"
    Start-Sleep -Seconds 2
    Start-Process $browser -ArgumentList "--new-window --kiosk --user-data-dir=`"$tvProfile`" --window-position=$TvPosX,$TvPosY --window-size=$TvWidth,$TvHeight --disable-application-cache $tvUrl"
} else {
    Start-Process $systemUrl
    Start-Process $tvUrl
}
