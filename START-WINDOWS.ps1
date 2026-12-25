$ErrorActionPreference = 'Stop'
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
Write-Host "SKYDIVE AI + JARVIS - Windows local launcher" -ForegroundColor Cyan

function Require-Command($Name, $InstallHint) {
  if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
    throw "$Name was not found. $InstallHint Install it, close and reopen PowerShell, then run this script again."
  }
}
Require-Command "python" "Install Python 3.11 or 3.12 from https://www.python.org/downloads/windows/ and enable 'Add python.exe to PATH'."
Require-Command "node" "Install Node.js 20 LTS from https://nodejs.org/ and reopen PowerShell."
Require-Command "npm" "npm is installed with Node.js. Repair/reinstall Node.js 20 LTS from https://nodejs.org/."

$pyVersion = & python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ($LASTEXITCODE -ne 0) { throw "Python could not run. Reinstall Python 3.11/3.12 and enable PATH." }
if ($pyVersion -notmatch '^3\.(11|12)$') { throw "Detected Python $pyVersion. This project setup is tested for Python 3.11 or 3.12. Install one of those versions and ensure 'py -3.11' or 'py -3.12' works." }

if (-not (Test-Path "$Root\.env")) {
  Copy-Item "$Root\.env.example" "$Root\.env"
  Write-Host "Created .env. Add your OPENAI_API_KEY and replace JWT_SECRET before using accounts beyond local testing." -ForegroundColor Yellow
}
if (-not (Test-Path "$Root\backend\.venv")) { & python -m venv "$Root\backend\.venv" }
$Py = "$Root\backend\.venv\Scripts\python.exe"
$Pip = "$Root\backend\.venv\Scripts\pip.exe"
Write-Host "Installing backend dependencies (first run may take a few minutes)..." -ForegroundColor Yellow
& $Pip install --upgrade pip
& $Pip install -r "$Root\backend\requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed. Review the pip error above; then rerun START-WINDOWS.ps1." }

Write-Host "Installing frontend dependencies..." -ForegroundColor Yellow
Push-Location "$Root\frontend"
& npm install
if ($LASTEXITCODE -ne 0) { Pop-Location; throw "npm install failed. Install Node.js 20 LTS and rerun this script." }
Pop-Location

$BackendCommand = "Set-Location '$Root\backend'; & '$Py' -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"
$FrontendCommand = "Set-Location '$Root\frontend'; npm run dev -- --hostname 127.0.0.1"
Start-Process powershell -ArgumentList @('-NoExit','-ExecutionPolicy','Bypass','-Command',$BackendCommand)
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList @('-NoExit','-ExecutionPolicy','Bypass','-Command',$FrontendCommand)
Write-Host "\nServices are starting in two new PowerShell windows." -ForegroundColor Green
Write-Host "App:      http://localhost:3000"
Write-Host "API docs: http://localhost:8000/docs"
Write-Host "Health:   http://localhost:8000/health"
Write-Host "Use the latest Chrome or Edge for microphone input and spoken replies. Keep both service windows open."
