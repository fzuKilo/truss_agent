@echo off
REM ====================================================
REM 桁架结构智能设计系统 - 快速启动脚本
REM Truss Agent - Quick Start
REM ====================================================

title 桁架结构智能设计系统

REM 切换到脚本所在目录
cd /d "%~dp0"

echo.
echo ========================================
echo   桁架结构智能设计系统
echo   Truss Agent - AI Powered Truss Design
echo ========================================
echo.
echo 正在启动系统...
echo.

REM 检查是否有 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] 未检测到 Python！
    echo.
    echo 请先安装 Python 3.8 或更高版本。
    echo 下载地址: https://www.python.org/downloads/
    echo.
    pause
    exit /b 1
)

REM 运行主程序
python run_full_workflow_test.py

REM 暂停以查看结果
echo.
echo ========================================
pause
