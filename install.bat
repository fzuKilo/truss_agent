@echo off
REM Simple installation script for Truss Design System
REM Date: 2025-11-19

title Truss Design System - Installation

echo ================================================================================
echo   TRUSS DESIGN SYSTEM - INSTALLATION
echo ================================================================================
echo.
echo This script will install the Truss Design system to your computer.
echo.
echo Installation includes:
echo   1. Backend server (Python or exe)
echo   2. AutoCAD plugin (if compiled)
echo   3. Desktop shortcuts
echo.
echo ================================================================================
echo.

pause

REM Set installation directory
set INSTALL_DIR=C:\TrussAgent
set BACKEND_DIR=%INSTALL_DIR%\Backend
set PLUGIN_DIR=%INSTALL_DIR%\AutoCADPlugin

echo.
echo [STEP 1] Checking prerequisites...
echo ========================================

REM Check admin rights (optional but recommended)
net session >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Not running as administrator
    echo Some features may not install properly
    echo.
    choice /C YN /M "Continue anyway?"
    if errorlevel 2 goto :cancel
)

echo [OK] Prerequisites checked
echo.

echo [STEP 2] Creating installation directories...
echo ========================================

if not exist "%INSTALL_DIR%" mkdir "%INSTALL_DIR%"
if not exist "%BACKEND_DIR%" mkdir "%BACKEND_DIR%"
if not exist "%PLUGIN_DIR%" mkdir "%PLUGIN_DIR%"

echo [OK] Directories created:
echo   - %INSTALL_DIR%
echo   - %BACKEND_DIR%
echo   - %PLUGIN_DIR%
echo.

echo [STEP 3] Installing backend server...
echo ========================================

REM Check if exe version exists
if exist "truss_agent\dist\TrussBackend.exe" (
    echo [INFO] Installing exe version...
    copy "truss_agent\dist\TrussBackend.exe" "%BACKEND_DIR%\" >nul
    echo [OK] Backend exe copied
) else (
    echo [INFO] Exe not found, copying Python version...
    xcopy "truss_agent" "%BACKEND_DIR%\" /E /I /Y >nul
    echo [OK] Backend Python files copied
)

echo.

echo [STEP 4] Installing AutoCAD plugin...
echo ========================================

REM Check if plugin DLL exists
if exist "TrussDesignPlugin\bin\Release\TrussDesignPlugin.dll" (
    copy "TrussDesignPlugin\bin\Release\TrussDesignPlugin.dll" "%PLUGIN_DIR%\" >nul
    echo [OK] Plugin (Release) copied
) else if exist "TrussDesignPlugin\bin\Debug\TrussDesignPlugin.dll" (
    copy "TrussDesignPlugin\bin\Debug\TrussDesignPlugin.dll" "%PLUGIN_DIR%\" >nul
    echo [OK] Plugin (Debug) copied
) else (
    echo [WARNING] Plugin DLL not found
    echo You need to compile the plugin first
    echo See: TrussDesignPlugin\INSTALL_GUIDE.txt
)

echo.

echo [STEP 5] Creating startup scripts...
echo ========================================

REM Create backend startup script
echo @echo off > "%BACKEND_DIR%\StartBackend.bat"
echo title Truss Design Backend >> "%BACKEND_DIR%\StartBackend.bat"
echo cd /d "%BACKEND_DIR%" >> "%BACKEND_DIR%\StartBackend.bat"
echo if exist TrussBackend.exe ( >> "%BACKEND_DIR%\StartBackend.bat"
echo     TrussBackend.exe >> "%BACKEND_DIR%\StartBackend.bat"
echo ) else ( >> "%BACKEND_DIR%\StartBackend.bat"
echo     python -m cad_plugin_server.main >> "%BACKEND_DIR%\StartBackend.bat"
echo ) >> "%BACKEND_DIR%\StartBackend.bat"

echo [OK] Startup script created
echo.

echo [STEP 6] Creating desktop shortcuts...
echo ========================================

REM Create shortcut for backend (using PowerShell)
powershell -Command "$WshShell = New-Object -ComObject WScript.Shell; $Shortcut = $WshShell.CreateShortcut('%USERPROFILE%\Desktop\Start Truss Backend.lnk'); $Shortcut.TargetPath = '%BACKEND_DIR%\StartBackend.bat'; $Shortcut.WorkingDirectory = '%BACKEND_DIR%'; $Shortcut.Description = 'Start Truss Design Backend Server'; $Shortcut.Save()"

if %errorlevel% equ 0 (
    echo [OK] Desktop shortcut created: Start Truss Backend.lnk
) else (
    echo [WARNING] Failed to create desktop shortcut
)

echo.

echo [STEP 7] Creating documentation...
echo ========================================

REM Copy user guides
if exist "Phase8_快速使用指南.txt" copy "Phase8_快速使用指南.txt" "%INSTALL_DIR%\" >nul
if exist "Phase9_快速使用指南.txt" copy "Phase9_快速使用指南.txt" "%INSTALL_DIR%\" >nul
if exist "TrussDesignPlugin\INSTALL_GUIDE.txt" copy "TrussDesignPlugin\INSTALL_GUIDE.txt" "%INSTALL_DIR%\" >nul

echo [OK] Documentation copied
echo.

echo ================================================================================
echo   INSTALLATION COMPLETE!
echo ================================================================================
echo.
echo Installation directory: %INSTALL_DIR%
echo.
echo Next steps:
echo.
echo   1. Start the backend server:
echo      - Double-click desktop shortcut: "Start Truss Backend"
echo      OR
echo      - Run: %BACKEND_DIR%\StartBackend.bat
echo.
echo   2. Load AutoCAD plugin:
echo      - Open AutoCAD
echo      - Type: NETLOAD
echo      - Browse to: %PLUGIN_DIR%\TrussDesignPlugin.dll
echo.
echo   3. Test connection:
echo      - In AutoCAD, type: TRUSSCHECK
echo.
echo   4. Design a truss:
echo      - Type: TRUSSDESIGN
echo      - Enter: Design a 12m span truss with 2m height
echo.
echo For detailed instructions, see:
echo   %INSTALL_DIR%\INSTALL_GUIDE.txt
echo.
echo ================================================================================
echo.

pause
goto :end

:cancel
echo.
echo Installation cancelled.
pause
exit /b 1

:end
