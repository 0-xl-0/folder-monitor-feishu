@echo off
chcp 65001 >nul
echo 开始监控文件夹...
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误：未找到 Python，请先安装 Python 3.8+
    pause
    exit /b 1
)

REM 检查配置文件是否存在
if not exist config.py (
    echo 错误：未找到配置文件 config.py
    echo 请复制 config.example.py 为 config.py 并填入配置信息
    pause
    exit /b 1
)

REM 运行监控脚本
python monitor_folder.py

pause
