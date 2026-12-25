# -*- coding: utf-8 -*-
"""配置读写。默认配置为通用占位内容，专属信息由 config.json 提供。"""
import json
import os
import sys
from datetime import date

APP_NAME = "小暖"

DEFAULT_CONFIG = {
    "her_name": "宝贝",
    "my_name": "我",
    "together_date": "2024-01-01",    # 在一起的日子（示例，可改）
    "monthly_anniversary_day": 18,    # 每月这一天是月纪念
    "pets": {
        "cat": {"name": "三花", "represents": "她"},
        "dog": {"name": "金毛", "represents": "我"},
    },
    "anniversaries": [
        {
            "name": "在一起纪念日",
            "month": 1,
            "day": 1,
            "message": "{her}，纪念日快乐！以后每年的今天，我都会比昨天更爱你一点点 💕",
        }
    ],
    "birthdays": [],   # 例：[{"name": "宝贝", "month": 5, "day": 31, "lunar": False}]
    "reminders": {
        "enabled": True,
        "items": [
            {"time": "09:30", "text": "该喝水啦 💧 先喝杯温水再开始忙吧"},
            {"time": "12:15", "text": "午餐时间到 🍱 再忙也要好好吃饭哦"},
            {"time": "15:30", "text": "眼睛该休息啦 👀 看看远处，起来走动一下"},
            {"time": "18:45", "text": "晚饭时间到 🍜 今天想吃点什么呀"},
            {"time": "22:30", "text": "不早啦，准备休息吧 🌙 明天我还在这里等你"},
        ],
    },
    "love_notes": {
        "enabled": True,
        "interval_min": 75,    # 平均每 75 分钟冒出一句
        "notes": [],           # 留空 = 用内置情话库
    },
    "position": None,          # 记住她摆放的位置 [x, y]
    "autostart": False,
}


def exe_dir():
    """exe 所在目录（开发时是源码目录）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_dir():
    """素材资源目录：打包后是解压目录下的 assets，开发时是源码旁的 assets。"""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", exe_dir())
        return os.path.join(base, "assets")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


def config_path():
    """config.json 放 exe 旁边；macOS 打包版优先放 .app 所在文件夹，否则退回系统配置目录。"""
    if sys.platform == "darwin" and getattr(sys, "frozen", False):
        # exe_dir = XiaoNuan.app/Contents/MacOS → 上三级 = .app 所在文件夹
        parent = os.path.abspath(os.path.join(exe_dir(), "..", "..", ".."))
        candidate = os.path.join(parent, "config.json")
        if os.path.exists(candidate):       # 她放的专属配置，优先用
            return candidate
        try:
            probe = os.path.join(parent, ".write_test")
            with open(probe, "w") as f:
                f.write("")
            os.remove(probe)
            return candidate
        except OSError:
            pass
        d = os.path.join(os.path.expanduser("~"), "Library", "Application Support", APP_NAME)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "config.json")
    d = exe_dir()
    try:
        probe = os.path.join(d, ".write_test")
        with open(probe, "w") as f:
            f.write("")
        os.remove(probe)
        return os.path.join(d, "config.json")
    except OSError:
        d = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), APP_NAME)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, "config.json")


def _merge(base, override):
    out = json.loads(json.dumps(base))  # 深拷贝默认配置

    def walk(b, o):
        for k, v in o.items():
            if k in b and isinstance(b[k], dict) and isinstance(v, dict):
                walk(b[k], v)
            else:
                b[k] = v

    walk(out, override)
    return out


def load_config():
    path = config_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return _merge(DEFAULT_CONFIG, json.load(f))
        except (OSError, ValueError):
            pass  # 配置损坏时回退默认
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    save_config(cfg)
    return cfg


def save_config(cfg):
    try:
        with open(config_path(), "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def days_together(cfg):
    """在一起第几天（当天算第 1 天）。"""
    try:
        start = date.fromisoformat(cfg["together_date"])
    except (ValueError, KeyError):
        return 0
    return (date.today() - start).days + 1


def next_occurrence(month, day):
    """(month, day) 的下一次出现日期，含今天。"""
    today = date.today()
    try:
        d = today.replace(month=month, day=day)
    except ValueError:
        d = today.replace(month=month, day=28)
    if d < today:
        try:
            d = today.replace(year=today.year + 1, month=month, day=day)
        except ValueError:
            d = today.replace(year=today.year + 1, month=month, day=28)
    return d


def days_until(d):
    return (d - date.today()).days


# ---- 开机自启（Windows 注册表 / macOS launchd）----
_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
_RUN_NAME = "XiaoNuan"


def _launch_agent_path():
    return os.path.join(os.path.expanduser("~"), "Library", "LaunchAgents", "com.xiaonuan.pet.plist")


def _mac_set_autostart(enable):
    path = _launch_agent_path()
    if enable:
        exe = sys.executable if getattr(sys, "frozen", False) else None
        if not exe:
            return
        plist = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
            '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
            '<plist version="1.0">\n<dict>\n'
            "\t<key>Label</key>\n\t<string>com.xiaonuan.pet</string>\n"
            "\t<key>ProgramArguments</key>\n\t<array>\n\t\t<string>{}</string>\n\t</array>\n"
            "\t<key>RunAtLoad</key>\n\t<true/>\n"
            "</dict>\n</plist>\n"
        ).format(exe)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(plist)
    else:
        try:
            os.remove(path)
        except FileNotFoundError:
            pass


def set_autostart(enable):
    if sys.platform == "darwin":
        _mac_set_autostart(enable)
        return
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_SET_VALUE)
        if enable:
            exe = sys.executable if getattr(sys, "frozen", False) else sys.argv[0]
            winreg.SetValueEx(key, _RUN_NAME, 0, winreg.REG_SZ, '"{}"'.format(exe))
        else:
            try:
                winreg.DeleteValue(key, _RUN_NAME)
            except FileNotFoundError:
                pass
    except (ImportError, OSError):
        pass


def is_autostart():
    if sys.platform == "darwin":
        return os.path.exists(_launch_agent_path())
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, _RUN_KEY, 0, winreg.KEY_READ)
        winreg.QueryValueEx(key, _RUN_NAME)
        return True
    except (ImportError, OSError):
        return False
