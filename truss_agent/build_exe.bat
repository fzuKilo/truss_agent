@echo off
REM Build script for Truss Backend executable
REM Date: 2025-11-19

echo ================================================================================
echo Building Truss Backend Executable
echo ================================================================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found
    echo Please install Python 3.8+ and add to PATH
    pause
    exit /b 1
)

echo [OK] Python found
echo.

REM Check/Install PyInstaller
echo [INFO] Checking PyInstaller...
python -c "import PyInstaller" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing PyInstaller...
    pip install pyinstaller
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to install PyInstaller
        pause
        exit /b 1
    )
)

echo [OK] PyInstaller ready
echo.

REM Clean previous build
echo [INFO] Cleaning previous build...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__
echo [OK] Cleaned
echo.

REM Build executable
echo ================================================================================
echo Building executable... (This may take 5-10 minutes)
echo ================================================================================
echo.

pyinstaller build_backend.spec

if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Build failed!
    echo Check the error messages above
    pause
    exit /b 1
)

echo.
echo ================================================================================
echo Build Complete!
echo ================================================================================
echo.
echo Output: dist\TrussBackend.exe
echo Size:
dir dist\TrussBackend.exe | find "TrussBackend.exe"
echo.
echo To test:
echo   cd dist
echo   TrussBackend.exe
echo.
echo ================================================================================

pause
