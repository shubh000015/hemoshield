Set-Location "$PSScriptRoot\..\backend"
if (-not (Test-Path ".\.env") -and (Test-Path ".\.env.example")) {
  Write-Host "Tip: copy .env.example to .env and set ABUSE_CH_AUTH_KEY for Threat Lens intel."
}
& .\.venv\Scripts\uvicorn main:app --host 127.0.0.1 --port 8000