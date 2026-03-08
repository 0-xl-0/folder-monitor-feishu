# 🚀 快速开始指南

## 5 分钟上手

### 步骤 1：下载项目

```bash
git clone https://github.com/YOUR_USERNAME/folder-monitor-feishu.git
cd folder-monitor-feishu
```

或下载 ZIP 文件并解压。

### 步骤 2：安装依赖

```bash
pip install -r requirements.txt
```

### 步骤 3：配置

```bash
# 复制配置示例
cp config.example.py config.py

# 编辑配置文件（使用你喜欢的编辑器）
# Windows: notepad config.py
# Linux/Mac: nano config.py 或 vim config.py
```

修改以下两项：

```python
# 1. 要监控的文件夹路径
WATCH_PATH = r"D:\Your\Folder\Path"  # Windows
# 或
WATCH_PATH = "/home/user/folder"     # Linux/Mac

# 2. 飞书 Webhook 地址
WEBHOOK = "https://open.feishu.cn/open-apis/bot/v2/hook/YOUR_TOKEN"
```

### 步骤 4：获取飞书 Webhook

1. 打开飞书，进入要接收通知的群聊
2. 点击右上角 **设置**（齿轮图标）
3. 选择 **添加机器人**
4. 点击 **自定义机器人**
5. 填写名称（如"文件夹监控"），可选添加头像
6. 点击 **添加**
7. 复制 **Webhook 地址**（类似 `https://open.feishu.cn/open-apis/bot/v2/hook/xxx`）
8. 粘贴到 `config.py` 的 `WEBHOOK` 配置项

### 步骤 5：运行

**Windows:**
```bash
python monitor_folder.py
```
或双击 `start.bat`

**Linux/Mac:**
```bash
chmod +x start.sh
./start.sh
```

### 步骤 6：测试

在监控文件夹中创建一个新文件，你应该会在飞书群收到通知！

---

## 常见问题

### Q: 收不到通知？

**A:** 检查以下几点：
1. Webhook 地址是否正确（完整复制，不要有空格）
2. 飞书机器人是否被禁用
3. 网络连接是否正常
4. 查看控制台是否有 "Send failed" 错误

### Q: 脚本报错 "ModuleNotFoundError"？

**A:** 依赖未安装，运行：
```bash
pip install -r requirements.txt
```

### Q: 如何后台运行？

**Windows:** 使用任务计划程序或 Winaero Tweaker

**Linux:** 
```bash
# 方法 1: nohup
nohup python3 monitor_folder.py > monitor.log 2>&1 &

# 方法 2: systemd（推荐，见 folder-monitor.service）
sudo cp folder-monitor.service /etc/systemd/system/
sudo systemctl enable folder-monitor
sudo systemctl start folder-monitor
```

### Q: 如何停止监控？

**A:** 在运行脚本的终端按 `Ctrl+C`

### Q: 消息太多/太少？

**A:** 调整 `config.py` 中的防抖时间：
```python
DEBOUNCE_INTERVAL = 5.0  # 增大此值减少通知频率
```

---

## 下一步

- 查看 [README.md](README.md) 了解更多配置选项
- 提交 Issue 报告问题或提出建议
- Star 项目支持开发者！
