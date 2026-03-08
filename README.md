# 📁 Folder Monitor for Feishu

一个基于 Python 的文件夹监控工具，实时监控指定目录的文件变化，并通过飞书机器人发送精美的通知消息。

## ✨ 功能特性

- 🔍 **实时监控** - 使用 watchdog 库监听文件系统事件（创建、修改、删除、重命名）
- 📱 **飞书通知** - 通过飞书机器人 Webhook 发送消息
- 🌳 **文件树展示** - 新增文件夹时自动显示目录结构（最多 2 层）
- 🎯 **智能过滤** - 自动抑制连带事件，避免消息轰炸
- ⏱️ **防抖处理** - 相同文件 5 秒内不重复通知
- 📊 **智能省略** - 文件超过 5 个自动用省略号显示

## 📋 消息格式示例

### 新增文件夹
```
【共享文件夹】✏️新增文件夹：📁project
├── 📁 src/
├── ── 📄 main.py
├── ── 📄 utils.py
├── ── 📄 config.py
├── ── 📄 test.py
├── ── 📄 readme.md
└── ── ... 还有 3 个文件
├── 📁 docs/
└── ── 📄 guide.pdf
└── 📄 requirements.txt
```

### 文件操作
| 操作 | 消息格式 |
|------|---------|
| 新增 | `【共享文件夹】✏️新增：📄filename.txt` |
| 修改 | `【共享文件夹】✏️修改：📄filename.txt` |
| 删除 | `【共享文件夹】🗑️删除：📄filename.txt` |
| 删除文件夹 | `【共享文件夹】🗑️删除文件夹：📁foldername` |
| 重命名 | `【共享文件夹】🔄重命名：📄old.txt → 📄new.txt` |

## 🚀 快速开始

### 1. 环境要求

- Python 3.8+
- 飞书群聊（用于接收通知）

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置

复制配置示例文件并修改：

```bash
cp config.example.py config.py
```

编辑 `config.py`，填入你的配置：

```python
# 要监控的文件夹路径
WATCH_PATH = r"/path/to/your/folder"

# 飞书机器人 Webhook 地址
WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_WEBHOOK_HERE"

# 通知中显示的文件夹名称
FOLDER_NAME = "共享文件夹"
```

### 4. 获取飞书机器人 Webhook

1. 打开飞书群聊
2. 点击右上角设置 → **添加机器人**
3. 选择 **自定义机器人**
4. 填写机器人名称（如"文件夹监控"）
5. 复制 **Webhook 地址**
6. 粘贴到 `config.py` 的 `WEBHOOK` 配置项

### 5. 运行

```bash
python monitor_folder.py
```

按 `Ctrl+C` 停止监控。

## 📁 项目结构

```
folder-monitor-feishu/
├── monitor_folder.py      # 主程序
├── config.example.py      # 配置示例
├── config.py              # 实际配置（需自行创建，已加入 .gitignore）
├── requirements.txt       # Python 依赖
├── README.md              # 项目文档
└── .gitignore             # Git 忽略文件
```

## ⚙️ 高级配置

### 修改监控路径

支持绝对路径和相对路径：

```python
# Windows
WATCH_PATH = r"D:\Shared\Documents"

# Linux/Mac
WATCH_PATH = "/home/user/shared/documents"
```

### 调整防抖时间

在 `monitor_folder.py` 中修改：

```python
# 文件夹创建等待时间（秒）
FOLDER_WAIT_TIME = 1.5

# 文件删除延迟时间（秒）
DELETE_DELAY = 5.0

# 通知防抖间隔（秒）
DEBOUNCE_INTERVAL = 5.0
```

### 修改文件树显示规则

```python
# 顶级文件显示数量上限
MAX_FILES_DISPLAY = 5

# 子文件夹文件显示数量上限
MAX_SUBFILES_DISPLAY = 5
```

## 🔧 开机自启

### Windows

**方法 1：任务计划程序**

1. 打开 **任务计划程序**
2. 点击 **创建基本任务**
3. 名称：`文件夹监控`
4. 触发器：**计算机启动时**
5. 操作：**启动程序**
   - 程序：`python.exe`
   - 参数：`monitor_folder.py`
   - 起始于：`/path/to/project`

**方法 2：启动文件夹**

创建批处理文件 `start_monitor.bat`：

```batch
@echo off
cd /d "C:\path\to\folder-monitor-feishu"
python monitor_folder.py
```

将快捷方式放入启动文件夹：`shell:startup`

### Linux/Mac

**使用 systemd（推荐）**

创建服务文件 `/etc/systemd/system/folder-monitor.service`：

```ini
[Unit]
Description=Folder Monitor for Feishu
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/folder-monitor-feishu
ExecStart=/usr/bin/python3 /path/to/folder-monitor-feishu/monitor_folder.py
Restart=always

[Install]
WantedBy=multi-user.target
```

启用服务：

```bash
sudo systemctl enable folder-monitor
sudo systemctl start folder-monitor
```

**使用 nohup**

```bash
nohup python3 monitor_folder.py > monitor.log 2>&1 &
```

## 🛠️ 故障排查

### 收不到通知

1. 检查 Webhook 地址是否正确
2. 确认网络连接正常
3. 检查飞书机器人是否被禁用

### 脚本启动失败

1. 确认 Python 3.8+ 已安装
2. 运行 `pip install -r requirements.txt` 安装依赖
3. 检查监控路径是否存在且可访问

### 消息格式异常

1. 确认 `config.py` 配置正确
2. 检查文件夹权限
3. 查看控制台输出的错误信息

### 消息太多/太少

- **太多**：检查是否有多个监控实例在运行
- **太少**：检查防抖时间配置，确认文件事件被正确触发

## 📝 注意事项

⚠️ **重要提示**：

1. 脚本需要保持运行才能监控文件变化
2. 确保监控路径存在且可访问
3. 飞书 Webhook 地址不要泄露给他人
4. 不要将 `config.py` 提交到 Git（已加入 `.gitignore`）

## 📄 许可证

MIT License

## 🤝 贡献

欢迎提交 Issue 和 Pull Request！

## 📧 联系方式

如有问题，请在 GitHub 提交 Issue。
