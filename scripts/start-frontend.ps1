Set-Location "$PSScriptRoot\..\frontend"
if (Get-NetTCPConnection -LocalPort 5173 -ErrorAction SilentlyContinue) {
  npm run dev:kill-port
}
npm run dev