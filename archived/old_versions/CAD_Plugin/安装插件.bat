@echo off
REM Truss Design Plugin Installer for AutoCAD
title Truss Design Plugin - Installer

echo ================================================================================
echo   Truss Design Plugin - AutoCAD Installer
echo   桁架智能设计插件 - 安装程序
echo ================================================================================
echo.

set PLUGIN_DIR=%~dp0
set PLUGIN_LSP=%PLUGIN_DIR%truss_design.lsp
set AUTOLOAD_LSP=%PLUGIN_DIR%acaddoc.lsp

echo [步骤 1/3] 检查插件文件...
echo.

if not exist "%PLUGIN_LSP%" (
    echo [ERROR] 未找到 truss_design.lsp
    pause
    exit /b 1
)

if not exist "%AUTOLOAD_LSP%" (
    echo [ERROR] 未找到 acaddoc.lsp
    pause
    exit /b 1
)

echo [OK] 插件文件检查完成
echo.

echo [步骤 2/3] 安装说明
echo.
echo 请选择安装方式:
echo.
echo 方式1: 手动加载 (推荐测试时使用)
echo   1. 打开AutoCAD
echo   2. 输入命令: APPLOAD
echo   3. 浏览并选择: %PLUGIN_LSP%
echo   4. 点击"加载"
echo.
echo 方式2: 自动加载 (推荐正式使用)
echo   将本目录添加到AutoCAD支持文件搜索路径
echo   工具 - 选项 - 文件 - 支持文件搜索路径
echo   添加: %PLUGIN_DIR%
echo.

echo [步骤 3/3] 打开插件目录
echo.
explorer "%PLUGIN_DIR%"

echo.
echo ================================================================================
echo   安装准备完成!
echo ================================================================================
echo.
echo 下一步:
echo   1. 启动Python后端: start_api_server.bat
echo   2. 打开AutoCAD
echo   3. 加载插件
echo   4. 输入命令: TRUSSHELP
echo.
pause
