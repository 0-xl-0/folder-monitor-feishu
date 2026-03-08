"""
Folder Monitor for Feishu
实时监控文件夹变化并发送飞书通知
"""

import os
import time
import requests
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

# 导入配置
try:
    from config import WATCH_PATH, WEBHOOK, FOLDER_NAME
except ImportError:
    print("错误：未找到配置文件 config.py")
    print("请复制 config.example.py 为 config.py 并填入配置信息")
    exit(1)

# 图标映射
ACTION_ICONS = {
    "新增": "✏️",
    "新增文件夹": "✏️",
    "修改": "✏️",
    "删除": "🗑️",
    "删除文件夹": "🗑️",
    "重命名": "🔄",
}

FILE_ICON = "📄"
FOLDER_ICON = "📁"

# 配置常量
FOLDER_WAIT_TIME = 1.5      # 文件夹创建等待时间（秒）
DELETE_DELAY = 5.0          # 文件删除延迟时间（秒）
DEBOUNCE_INTERVAL = 5.0     # 通知防抖间隔（秒）
SUPPRESS_DURATION = 10.0    # 事件抑制时长（秒）
MAX_FILES_DISPLAY = 5       # 顶级文件显示数量上限
MAX_SUBFILES_DISPLAY = 5    # 子文件夹文件显示数量上限


class MonitorHandler(FileSystemEventHandler):
    """文件夹事件处理器"""
    
    def __init__(self):
        self.last_notify = {}
        self.pending_folders = {}
        self.suppress_until = {}
        self.pending_deletes = {}
    
    def on_created(self, event):
        """文件或文件夹创建事件"""
        name = os.path.basename(event.src_path)
        
        if event.is_directory:
            if self._is_suppressed(event.src_path):
                return
            self.pending_folders[event.src_path] = {
                'name': name,
                'time': time.time(),
                'notified': False
            }
        else:
            if self._is_suppressed(event.src_path):
                return
            # 检查是否在任何 pending 文件夹内
            for folder_path, info in self.pending_folders.items():
                if not info['notified'] and event.src_path.startswith(folder_path + os.sep):
                    return
            self._notify("新增", name, is_dir=False)
    
    def on_modified(self, event):
        """文件修改事件"""
        # 完全忽略文件夹的 modified 事件
        if event.is_directory:
            return
        # 忽略在 pending 文件夹内的文件
        for folder_path, info in self.pending_folders.items():
            if not info['notified'] and event.src_path.startswith(folder_path + os.sep):
                return
        if self._is_suppressed(event.src_path):
            return
        self._notify("修改", os.path.basename(event.src_path), is_dir=False)
    
    def on_deleted(self, event):
        """文件或文件夹删除事件"""
        name = os.path.basename(event.src_path)
        
        # 判断是否是文件夹：通过文件名特征（没有扩展名）
        # 因为删除时文件夹已不存在，event.is_directory 可能不准确
        is_folder = self._looks_like_folder(name)
        
        if is_folder:
            # 文件夹删除：立即通知，并抑制该路径及其子路径
            self._suppress_path(event.src_path, SUPPRESS_DURATION + 5)
            # 取消该文件夹内待处理的通知
            self.pending_deletes = {p: v for p, v in self.pending_deletes.items() 
                                    if not p.startswith(event.src_path + os.sep)}
            self._notify("删除文件夹", name, is_dir=True)
        else:
            if self._is_suppressed(event.src_path):
                return
            # 延迟处理删除事件，等待可能的文件夹删除
            self.pending_deletes[event.src_path] = ("删除", name, time.time(), False)
    
    def on_moved(self, event):
        """文件或文件夹重命名/移动事件"""
        if self._is_suppressed(event.src_path) or self._is_suppressed(event.dest_path):
            return
        old_name = os.path.basename(event.src_path)
        new_name = os.path.basename(event.dest_path)
        is_dir = event.is_directory
        action = "重命名文件夹" if is_dir else "重命名"
        
        # 重命名后抑制新路径的修改事件
        self._suppress_path(event.dest_path, 3)
        
        self._notify(action, f"{old_name} → {new_name}", is_dir=is_dir)
    
    def _looks_like_folder(self, name):
        """判断名称是否像文件夹（没有常见文件扩展名）"""
        if name.endswith(('/', '\\')):
            return True
        file_exts = ['.txt', '.doc', '.docx', '.xls', '.xlsx', '.pdf', '.jpg', 
                     '.png', '.dat', '.json', '.xml', '.csv', '.py', '.zip', 
                     '.rar', '.exe', '.dll', '.ini', '.cfg', '.log']
        if any(name.lower().endswith(ext) for ext in file_exts):
            return False
        return True
    
    def _suppress_path(self, path, seconds):
        """抑制某个路径的事件"""
        self.suppress_until[path] = time.time() + seconds
    
    def _is_suppressed(self, path):
        """检查路径是否在被抑制的文件夹内"""
        now = time.time()
        # 先清理过期的抑制
        for folder in list(self.suppress_until.keys()):
            if now > self.suppress_until[folder]:
                del self.suppress_until[folder]
        
        # 检查是否在任何被抑制的文件夹内
        for folder in self.suppress_until.keys():
            if path.startswith(folder + os.sep) or path == folder:
                return True
        return False
    
    def _process_pending_folders(self):
        """处理待通知的文件夹"""
        now = time.time()
        
        # 清理过期的 pending_folders
        for folder_path, info in list(self.pending_folders.items()):
            if info['notified'] and now - info['time'] > 60:
                del self.pending_folders[folder_path]
        
        # 找出所有可以通知的文件夹（不在其他 pending 文件夹内的）
        ready_folders = []
        for folder_path, info in self.pending_folders.items():
            if now - info['time'] >= FOLDER_WAIT_TIME and not info['notified']:
                is_nested = False
                for other_path, other_info in self.pending_folders.items():
                    if other_path != folder_path and not other_info['notified']:
                        if folder_path.startswith(other_path + os.sep):
                            is_nested = True
                            break
                if not is_nested:
                    ready_folders.append((folder_path, info))
        
        # 通知这些文件夹，并标记嵌套的文件夹
        notified_paths = []
        for folder_path, info in ready_folders:
            contents = self._list_contents(folder_path)
            self._notify("新增文件夹", info['name'], extra=contents, is_dir=True)
            info['notified'] = True
            notified_paths.append(folder_path)
            self._suppress_path(folder_path, SUPPRESS_DURATION)
        
        # 标记在已通知文件夹内的 pending 文件夹为已通知
        for folder_path, info in self.pending_folders.items():
            if not info['notified']:
                for notified_path in notified_paths:
                    if folder_path.startswith(notified_path + os.sep):
                        info['notified'] = True
                        break
        
        # 处理待处理的删除事件
        for path, (action, filename, event_time, is_dir) in list(self.pending_deletes.items()):
            if now - event_time >= DELETE_DELAY:
                if not self._is_suppressed(path):
                    self._notify(action, filename, is_dir=is_dir)
                del self.pending_deletes[path]
    
    def _list_contents(self, folder_path):
        """递归列出文件夹内容，类似文件树样式"""
        try:
            items = os.listdir(folder_path)
            if not items:
                return f"└── {FOLDER_ICON} (空文件夹)"
            
            # 分离文件和文件夹
            files = []
            dirs = []
            for item in sorted(items):
                full = os.path.join(folder_path, item)
                if os.path.isdir(full):
                    dirs.append(item)
                else:
                    files.append(item)
            
            # 文件夹全部显示，文件超过限制用省略号
            display_dirs = [('dir', d) for d in dirs]
            display_files = [('file', f) for f in files[:MAX_FILES_DISPLAY]]
            if len(files) > MAX_FILES_DISPLAY:
                display_files.append(('more', len(files) - MAX_FILES_DISPLAY))
            
            # 合并列表，文件夹在前
            display_items = display_dirs + display_files
            
            result = []
            total = len(display_items)
            for i, (item_type, item_name) in enumerate(display_items):
                is_last = (i == total - 1)
                prefix = "└── " if is_last else "├── "
                
                if item_type == 'dir':
                    result.append(f"{prefix}{FOLDER_ICON} {item_name}/")
                    # 递归显示子文件夹内容（最多一层）
                    sub_path = os.path.join(folder_path, item_name)
                    try:
                        sub_items = os.listdir(sub_path)
                        sub_files = [f for f in sub_items if not os.path.isdir(os.path.join(sub_path, f))]
                        sub_dirs = [d for d in sub_items if os.path.isdir(os.path.join(sub_path, d))]
                        
                        # 子文件夹：所有子文件夹都显示，文件超过限制用省略号
                        sub_display_dirs = [('dir', d) for d in sub_dirs]
                        sub_display_files = [('file', f) for f in sub_files[:MAX_SUBFILES_DISPLAY]]
                        if len(sub_files) > MAX_SUBFILES_DISPLAY:
                            sub_display_files.append(('more', len(sub_files) - MAX_SUBFILES_DISPLAY))
                        
                        sub_display_items = sub_display_dirs + sub_display_files
                        
                        sub_total = len(sub_display_items)
                        for j, (sub_type, sub_name) in enumerate(sub_display_items):
                            sub_is_last = (j == sub_total - 1)
                            sub_prefix = "└── ── " if sub_is_last else "├── ── "
                            if sub_type == 'more':
                                result.append(f"{sub_prefix}... 还有 {sub_name} 个文件")
                            elif sub_type == 'dir':
                                result.append(f"{sub_prefix}{FOLDER_ICON} {sub_name}/")
                            else:
                                result.append(f"{sub_prefix}{FILE_ICON} {sub_name}")
                    except Exception:
                        result.append(f"    └── ── (读取失败)")
                elif item_type == 'file':
                    result.append(f"{prefix}{FILE_ICON} {item_name}")
                else:  # more
                    result.append(f"{prefix}... 还有 {item_name} 个文件")
            
            return "\n".join(result)
        except Exception as e:
            return f"(无法读取内容：{e})"
    
    def _notify(self, action, filename, extra=None, is_dir=None):
        """发送通知"""
        now = time.time()
        # 使用 action+path 作为防抖键，避免不同操作互相影响
        notify_key = f"{action}:{filename}"
        
        if notify_key in self.last_notify and now - self.last_notify[notify_key] < DEBOUNCE_INTERVAL:
            return
        self.last_notify[notify_key] = now
        
        action_icon = ACTION_ICONS.get(action, "📁")
        
        if extra:
            msg = f"【{FOLDER_NAME}】{action_icon}{action}：{FOLDER_ICON}{filename}\n{extra}"
        else:
            if "→" in filename:
                parts = filename.split(" → ")
                def get_icon(name):
                    if name.endswith(('/', '\\')):
                        return FOLDER_ICON
                    file_exts = ['.txt', '.doc', '.docx', '.xls', '.xlsx', '.pdf', 
                                 '.jpg', '.png', '.dat', '.json', '.xml', '.csv']
                    if any(name.lower().endswith(ext) for ext in file_exts):
                        return FILE_ICON
                    return FOLDER_ICON
                msg = f"【{FOLDER_NAME}】{action_icon}{action}：{get_icon(parts[0])}{parts[0]} → {get_icon(parts[1])}{parts[1]}"
            else:
                # 直接使用 is_dir 参数决定图标
                if is_dir is True:
                    item_icon = FOLDER_ICON
                elif is_dir is False:
                    item_icon = FILE_ICON
                else:
                    # is_dir 为 None 时，通过扩展名判断
                    if filename.endswith(('/', '\\')):
                        item_icon = FOLDER_ICON
                    else:
                        file_exts = ['.txt', '.doc', '.docx', '.xls', '.xlsx', '.pdf', 
                                     '.jpg', '.png', '.dat', '.json', '.xml', '.csv', 
                                     '.py', '.zip', '.rar']
                        if any(filename.lower().endswith(ext) for ext in file_exts):
                            item_icon = FILE_ICON
                        else:
                            item_icon = FOLDER_ICON
                msg = f"【{FOLDER_NAME}】{action_icon}{action}：{item_icon}{filename}"
        
        try:
            payload = {
                "msg_type": "text",
                "content": {"text": msg}
            }
            requests.post(WEBHOOK, json=payload, timeout=5)
            # 控制台输出（去除 emoji，避免编码问题）
            ascii_msg = msg.replace("📁", "[DIR]").replace("📄", "[F]") \
                          .replace("✏️", "[M]").replace("🗑️", "[D]").replace("🔄", "[R]")
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {ascii_msg[:60]}")
        except Exception as e:
            print(f"Send failed: {e}")


def main():
    """主函数"""
    # 检查监控路径
    if not os.path.exists(WATCH_PATH):
        print(f"错误：监控路径不存在 - {WATCH_PATH}")
        exit(1)
    
    print(f"开始监控：{WATCH_PATH}")
    print("按 Ctrl+C 停止监控\n")
    
    handler = MonitorHandler()
    observer = Observer()
    observer.schedule(handler, WATCH_PATH, recursive=True)
    observer.start()
    
    try:
        while True:
            time.sleep(0.5)
            handler._process_pending_folders()
    except KeyboardInterrupt:
        print("\n监控已停止")
        observer.stop()
    observer.join()


if __name__ == "__main__":
    main()
