@echo off
setlocal
cd /d "%~dp0" || goto error
set "UV_PROJECT_ENVIRONMENT=%~dp0.venv-windows"
set "PYTHONUTF8=1"

set "UV_EXE=uv.exe"
where uv.exe >nul 2>nul
if not errorlevel 1 goto preparar

set "UV_EXE=%LOCALAPPDATA%\Microsoft\WinGet\Links\uv.exe"
if exist "%UV_EXE%" goto preparar
where winget.exe >nul 2>nul
if errorlevel 1 goto sin_uv
echo Instalando uv con WinGet...
winget install --id astral-sh.uv --exact --source winget --scope user --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto sin_uv
if not exist "%UV_EXE%" goto sin_uv

:preparar
"%UV_EXE%" sync --frozen --python 3.14
if errorlevel 1 goto error
"%UV_PROJECT_ENVIRONMENT%\Scripts\python.exe" manage.py run_local --settings=config.settings.development %*
if errorlevel 1 goto error
exit /b 0

:sin_uv
echo Instala uv desde https://docs.astral.sh/uv/getting-started/installation/ y vuelve a abrir este archivo.
:error
echo No se pudo iniciar BM Pozuelo. Revisa el mensaje anterior.
pause
exit /b 1
