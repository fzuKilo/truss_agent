@echo off
REM ====================================================
REM Truss Agent - PyInstaller 打包脚本
REM ====================================================

echo.
echo ========================================
echo   桁架结构智能设计系统 - 打包工具
echo   Truss Agent - Build Script
echo ========================================
echo.

REM 切换到项目目录
cd /d "%~dp0"

echo [1/4] 清理旧的打包文件...
if exist "build" rd /s /q "build"
if exist "dist" rd /s /q "dist"
if exist "TrussAgent.exe" del /f /q "TrussAgent.exe"

echo.
echo [2/4] 检查 PyInstaller...
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo [ERROR] PyInstaller 未安装！
    echo 正在安装 PyInstaller...
    pip install pyinstaller
    if errorlevel 1 (
        echo [ERROR] PyInstaller 安装失败！
        pause
        exit /b 1
    )
)

echo.
echo [3/4] 开始打包...
echo 这可能需要几分钟时间，请耐心等待...
echo.

pyinstaller --clean truss_agent.spec

if errorlevel 1 (
    echo.
    echo [ERROR] 打包失败！
    echo 请检查错误信息。
    pause
    exit /b 1
)

echo.
echo [4/4] 复制 exe 文件到项目根目录...
if exist "dist\TrussAgent.exe" (
    copy "dist\TrussAgent.exe" "TrussAgent.exe"
    echo.
    echo ========================================
    echo   打包成功！
    echo ========================================
    echo.
    echo exe 文件位置:
    echo   - %~dp0TrussAgent.exe
    echo   - %~dp0dist\TrussAgent.exe
    echo.
    echo 文件大小:
    for %%A in ("TrussAgent.exe") do echo   - %%~zA 字节
    echo.
    echo 使用方法:
    echo   双击 TrussAgent.exe 即可运行
    echo.
) else (
    echo.
    echo [ERROR] 未找到生成的 exe 文件！
    echo 打包可能失败，请检查错误信息。
)

echo.
echo 按任意键退出...
pause >nul
