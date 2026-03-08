#!/bin/bash

echo "开始监控文件夹..."
echo

# 检查 Python 是否安装
if ! command -v python3 &> /dev/null; then
    echo "错误：未找到 Python3，请先安装 Python 3.8+"
    exit 1
fi

# 检查配置文件是否存在
if [ ! -f "config.py" ]; then
    echo "错误：未找到配置文件 config.py"
    echo "请复制 config.example.py 为 config.py 并填入配置信息"
    echo "  cp config.example.py config.py"
    exit 1
fi

# 检查依赖是否安装
if ! python3 -c "import watchdog" 2>/dev/null; then
    echo "正在安装依赖..."
    pip3 install -r requirements.txt
fi

# 运行监控脚本
python3 monitor_folder.py
