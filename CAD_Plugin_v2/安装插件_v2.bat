@echo off
REM Truss Design Plugin v2.0 Installer for AutoCAD
title Truss Design Plugin v2.0 - Installer

echo ================================================================================
echo   Truss Design Plugin v2.0 - AutoCAD Installer
echo   桁架智能设计插件 v2.0 - 安装程序
echo ================================================================================
echo.

set PLUGIN_DIR=%~dp0
set PLUGIN_LSP=%PLUGIN_DIR%truss_design_v2.lsp
set AUTOLOAD_LSP=%PLUGIN_DIR%acaddoc_v2.lsp

echo [步骤 1/3] 检查插件文件...
echo.

if not exist "%PLUGIN_LSP%" (
    echo [ERROR] 未找到 truss_design_v2.lsp
    pause
    exit /b 1
)

if not exist "%AUTOLOAD_LSP%" (
    echo [ERROR] 未找到 acaddoc_v2.lsp
    pause
    exit /b 1
)

echo [OK] 插件文件检查完成
echo.

echo [步骤 2/3] v2.0插件说明
echo.
echo 版本: 2.0 (Enhanced with Auto-Drawing)
echo 新增功能:
echo   - 自动绘制桁架到CAD图纸
echo   - 从历史设计日志绘制
echo   - 增强的系统检查
echo.
echo 新增命令:
echo   - TRUSSDESIGN2  : 设计+自动绘制
echo   - TRUSSDRAW     : 从日志绘制
echo   - TRUSSCHECK2   : 增强的连接检查
echo   - TRUSSHELP2    : 显示帮助
echo.

echo [步骤 3/3] 安装方式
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

echo 打开插件目录...
echo.
explorer "%PLUGIN_DIR%"

echo.
echo ================================================================================
echo   安装准备完成!
echo ================================================================================
echo.
echo 下一步:
echo   1. 启动Python后端: truss_agent\start_api_server.bat
echo   2. 打开AutoCAD
echo   3. 加载插件 (见上方方式)
echo   4. 输入命令: TRUSSHELP2
echo.
echo 注意: v2.0与v1.0可以共存，互不影响
echo.
pause
