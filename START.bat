@echo off
REM ===================================================================
REM  Double-click launcher for Windows.
REM
REM  Running this by hand means four commands in two terminals, in the
REM  right order, every time - and forgetting `migrate` after a fresh
REM  download produces "no such table", while a mistyped `npm insatall`
REM  produces "'vite' is not recognized". Both happened.
REM
REM  This does the whole sequence, skips what is already done, and
REM  stops with a plain explanation when something is genuinely wrong
REM  rather than leaving a wall of red text.
REM ===================================================================

setlocal
cd /d "%~dp0"

echo(
echo  ================================================
echo   AI Software Engineering Platform
echo  ================================================
echo(

REM --- Python -------------------------------------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo  [X] Python is not installed, or not on your PATH.
    echo(
    echo      Install it from https://www.python.org/downloads/
    echo      IMPORTANT: tick "Add Python to PATH" in the installer.
    echo(
    pause
    exit /b 1
)
for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PYVER=%%v
echo  [OK] Python %PYVER%

REM --- Node ---------------------------------------------------------
node --version >nul 2>&1
if errorlevel 1 (
    echo  [X] Node.js is not installed, or not on your PATH.
    echo(
    echo      Install the LTS version from https://nodejs.org
    echo(
    pause
    exit /b 1
)
for /f %%v in ('node --version') do set NODEVER=%%v
echo  [OK] Node.js %NODEVER%
echo(

REM --- Backend dependencies ----------------------------------------
REM A virtual environment keeps these packages out of the system
REM Python, so nothing else on the machine is affected.
if not exist "backend\venv\Scripts\python.exe" (
    echo  Setting up the backend for the first time. This takes a
    echo  couple of minutes and only happens once.
    echo(
    python -m venv backend\venv
    if errorlevel 1 (
        echo  [X] Could not create the virtual environment.
        pause
        exit /b 1
    )
)

echo  Checking backend packages...
backend\venv\Scripts\python.exe -m pip install --quiet --upgrade pip
backend\venv\Scripts\python.exe -m pip install --quiet -r backend\requirements.txt
if errorlevel 1 (
    echo  [X] Could not install the backend packages.
    echo      Check your internet connection and run this file again.
    pause
    exit /b 1
)
echo  [OK] Backend packages ready

REM --- Configuration ------------------------------------------------
REM Without .env there is no AI provider at all, and the failure
REM appears much later as an unhelpful error during planning.
if not exist "backend\.env" (
    copy "backend\.env.example" "backend\.env" >nul
    echo(
    echo  [!] Created backend\.env from the example.
    echo      Open it and add ONE API key before generating a project.
    echo      The file lists free options.
    echo(
)

REM --- Database -----------------------------------------------------
REM Required after every download and every update. Skipping it is
REM what produces "no such table: ai_core_generationsession".
echo  Preparing the database...
backend\venv\Scripts\python.exe backend\manage.py migrate --noinput >nul 2>&1
if errorlevel 1 (
    echo  [X] The database step failed. Run this to see why:
    echo      backend\venv\Scripts\python.exe backend\manage.py migrate
    pause
    exit /b 1
)
echo  [OK] Database ready

REM --- Frontend dependencies ---------------------------------------
REM node_modules is deliberately not shipped: it would take the
REM download from about 1MB to several hundred.
if not exist "frontend\node_modules" (
    echo(
    echo  Setting up the interface for the first time. This takes a
    echo  few minutes and only happens once.
    echo(
    pushd frontend
    call npm install
    popd
    if not exist "frontend\node_modules" (
        echo  [X] Could not install the interface packages.
        echo      Check your internet connection and run this file again.
        pause
        exit /b 1
    )
)
echo  [OK] Interface packages ready
echo(

REM --- Start both servers -------------------------------------------
REM Separate windows, so each one's messages stay readable and either
REM can be stopped without killing the other.
echo  Starting the servers...
start "Platform - Backend"  cmd /k "cd /d "%~dp0backend" && venv\Scripts\python.exe manage.py runserver"
start "Platform - Interface" cmd /k "cd /d "%~dp0frontend" && npm run dev"

REM The interface needs a moment before the address responds; opening
REM the browser instantly would show a connection error.
echo  Waiting for the interface to start...
timeout /t 8 /nobreak >nul

start "" http://localhost:5173/ai-builder

echo(
echo  ================================================
echo   Running.
echo(
echo   Interface : http://localhost:5173/ai-builder
echo   Backend   : http://localhost:8000
echo(
echo   Two other windows opened - leave them running.
echo   Close them to stop the platform.
echo  ================================================
echo(
pause
