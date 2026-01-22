@echo off
REM Batch script to start the CAD Plugin API Server
REM Date: 2025-11-19

echo ================================================================================
echo Starting Truss Design API Server
echo ================================================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

echo [OK] Python found
echo.

REM Check if required packages are installed
echo [INFO] Checking required packages...
python -c "import fastapi" >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] FastAPI not found. Installing required packages...
    pip install fastapi uvicorn pydantic
)

python -c "import uvicorn" >nul 2>&1
if %errorlevel% neq 0 (
    echo [WARNING] Uvicorn not found. Installing...
    pip install uvicorn
)

echo [OK] Required packages are installed
echo.

REM Start the server
echo ================================================================================
echo Starting server at http://127.0.0.1:8000
echo Press Ctrl+C to stop the server
echo ================================================================================
echo.

python -m cad_plugin_server.main

pause
