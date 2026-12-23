@echo off
setlocal
if /I not "%~1"=="--publish" (
  echo Local validation: npm run build. Actual publication: scripts\deploy-cloudflare.cmd --publish
  exit /b 2
)
cd /d "%~dp0.." || exit /b 1
call node scripts\deploy-preflight.mjs || exit /b 1
call python -m pipeline validate || exit /b 1
call npm run build || exit /b 1
call node scripts\deploy-preflight.mjs || exit /b 1
call node_modules\.bin\wrangler.cmd pages deploy dist --project-name=signalpath-growth-intelligence --branch=main
exit /b %ERRORLEVEL%
