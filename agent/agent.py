#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""终端审计系统 - Windows 终端 Agent（可打包为独立 exe，员工无需安装 Python）

用法:
  python agent.py --server http://172.16.10.64:8765 --name 李伟业
  EndpointAgent.exe --install-autostart     # 安装开机自启并立即运行
  EndpointAgent.exe                          # 读取同目录 agent_config.json 并运行

配置文件 agent_config.json:
  {"server": "http://172.16.10.64:8765", "servers": ["http://172.16.10.64:8765", "http://PC-20260312VOEB:8765"],
   "name": "", "department": "未分组", "interval": 3}
  server 可以是字符串或地址数组；servers 提供备用地址，主地址不通时自动切换。
"""
import argparse
import base64
import ctypes
import hashlib
import io
import json
import os
import platform
import re
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime

VERSION = "3.3.0"
HERE = os.path.dirname(os.path.abspath(__file__))
APP_DIR = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else HERE
CONFIG_PATH = os.path.join(APP_DIR, "agent_config.json")
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA", APP_DIR), "EndpointAudit")
os.makedirs(DATA_DIR, exist_ok=True)
LOG_PATH = os.path.join(DATA_DIR, "agent.log")

try:
    from PIL import ImageGrab, Image
except ImportError:
    ImageGrab = Image = None
try:
    import psutil
except ImportError:
    psutil = None


def log(msg):
    line = "[%s] %s" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), msg)
    print(line, flush=True)
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return cfg if isinstance(cfg, dict) else {}
    except Exception:
        return {}


# 控制台通常部署在内网，忽略系统 HTTP_PROXY 环境变量，直连避免代理返回 502
_DIRECT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_json(url, method="GET", payload=None, timeout=8):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with _DIRECT_OPENER.open(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


_MUTEX_HANDLE = None


def single_instance():
    """Windows 互斥量，避免员工重复双击启动多个实例"""
    global _MUTEX_HANDLE
    if sys.platform != "win32":
        return True
    try:
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p]
        k.CreateMutexW.restype = ctypes.c_void_p
        _MUTEX_HANDLE = k.CreateMutexW(None, False, "Global\\EndpointAuditAgent3")
        return ctypes.get_last_error() != 183  # ERROR_ALREADY_EXISTS
    except Exception:
        return True


def install_autostart():
    """写入当前用户开机启动项（GBK 编码的启动 bat，不依赖 PowerShell/COM）"""
    if sys.platform != "win32":
        log("仅 Windows 支持开机自启")
        return False
    exe = sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__)
    startup = os.path.join(os.environ["APPDATA"], "Microsoft", "Windows",
                           "Start Menu", "Programs", "Startup")
    os.makedirs(startup, exist_ok=True)
    bat = os.path.join(startup, "终端审计Agent启动.bat")
    try:
        content = '@echo off\r\nstart "" "%s"\r\n' % exe
        with open(bat, "wb") as f:
            f.write(content.encode("gbk"))
        log("已写入开机自启: " + bat)
        return True
    except Exception as e:
        log("写入开机自启失败: %s" % e)
        return False


def local_ip(server_host):
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect((server_host, 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"


def monitor_count():
    return max(1, len(monitor_rects()))


def monitor_rects():
    if sys.platform != "win32":
        return []
    try:
        user32 = ctypes.windll.user32
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            user32.SetProcessDPIAware()
        rects = []
        CB = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p)
        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]
        def cb(hmon, hdc, lprc):
            r = ctypes.cast(lprc, ctypes.POINTER(RECT)).contents
            rects.append((r.left, r.top, r.right, r.bottom))
            return True
        user32.EnumDisplayMonitors(None, None, CB(cb), 0)
        # 虚拟显示/远程桌面可能枚举出重复或重叠的伪显示器，去重并限制最多 4 路
        rects = [r for r in rects if (r[2] - r[0]) > 100 and (r[3] - r[1]) > 100]
        rects.sort(key=lambda r: (r[2] - r[0]) * (r[3] - r[1]), reverse=True)
        uniq = []
        for r in rects:
            area = max(1, (r[2] - r[0]) * (r[3] - r[1]))
            dup = False
            for u in uniq:
                ix = max(0, min(r[2], u[2]) - max(r[0], u[0]))
                iy = max(0, min(r[3], u[3]) - max(r[1], u[1]))
                if ix * iy > area * 0.6:
                    dup = True
                    break
            if not dup:
                uniq.append(r)
        return uniq[:4]
    except Exception:
        return []


_live_stop = threading.Event()
_live_thread = None
_remote_active = threading.Event()


def screen_rects():
    """返回显示器逻辑坐标列表 [[left, top, right, bottom], ...] 用于远程控制坐标换算"""
    return [list(r) for r in monitor_rects()]


VK_MAP = {
    "enter": 0x0D, "return": 0x0D, "backspace": 0x08, "tab": 0x09,
    "escape": 0x1B, "esc": 0x1B, "space": 0x20, " ": 0x20,
    "shift": 0x10, "control": 0x11, "ctrl": 0x11, "alt": 0x12,
    "meta": 0x5B, "win": 0x5B, "os": 0x5B, "capslock": 0x14,
    "up": 0x26, "down": 0x28, "left": 0x25, "right": 0x27,
    "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
    "insert": 0x2D, "delete": 0x2E,
}
for _i in range(1, 13):
    VK_MAP["f%d" % _i] = 0x6F + _i

MOUSE_DOWN = {"left": 0x0002, "right": 0x0008, "middle": 0x0020}
MOUSE_UP = {"left": 0x0004, "right": 0x0010, "middle": 0x0040}
KEYEVENTF_KEYUP = 0x0002


def _keybd(vk, down):
    ctypes.windll.user32.keybd_event(vk, 0, 0 if down else KEYEVENTF_KEYUP, 0)


def _char_vk(ch):
    """返回 (vk, shift, ctrl, alt)，无法映射时返回 None"""
    u = ctypes.windll.user32
    res = u.VkKeyScanW(ord(ch))
    if res == -1:
        return None
    return (res & 0xFF, bool((res >> 8) & 1), bool((res >> 9) & 1), bool((res >> 10) & 1))


def _paste_text(text):
    """将含中文/特殊字符的文本写入剪贴板并发送 Ctrl+V"""
    u = ctypes.windll.user32
    k = ctypes.windll.kernel32
    k.GlobalAlloc.restype = ctypes.c_void_p
    k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = [ctypes.c_void_p]
    k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
    u.SetClipboardData.restype = ctypes.c_void_p
    data = (text + "\0").encode("utf-16-le")
    h = k.GlobalAlloc(0x0002, len(data))  # GMEM_MOVEABLE
    if not h:
        return
    p = k.GlobalLock(h)
    if not p:
        return
    ctypes.memmove(p, data, len(data))
    k.GlobalUnlock(h)
    if u.OpenClipboard(0):
        try:
            u.EmptyClipboard()
            u.SetClipboardData(13, h)  # CF_UNICODETEXT
        finally:
            u.CloseClipboard()
    _keybd(0x11, True)   # Ctrl
    _keybd(0x56, True)   # V
    _keybd(0x56, False)
    _keybd(0x11, False)


def apply_input_events(events):
    """在受控 Windows 终端上注入鼠标/键盘事件（绝对虚拟屏幕坐标）"""
    if sys.platform != "win32":
        return
    u = ctypes.windll.user32
    vx = u.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
    vy = u.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
    vw = max(1, u.GetSystemMetrics(78))
    vh = max(1, u.GetSystemMetrics(79))
    for ev in events:
        kind = ev.get("type")
        try:
            if kind in ("move", "button", "click", "wheel"):
                x = int(round(float(ev.get("x", 0))))
                y = int(round(float(ev.get("y", 0))))
                x = max(vx, min(vx + vw - 1, x))
                y = max(vy, min(vy + vh - 1, y))
                if kind in ("move", "button", "click"):
                    u.SetCursorPos(x, y)
                if kind == "button":
                    btn = str(ev.get("button", "left")).lower()
                    flag = MOUSE_DOWN.get(btn) if ev.get("down") else MOUSE_UP.get(btn)
                    if flag:
                        u.mouse_event(flag, 0, 0, 0, 0)
                elif kind == "click":
                    btn = str(ev.get("button", "left")).lower()
                    u.mouse_event(MOUSE_DOWN.get(btn, 0x0002), 0, 0, 0, 0)
                    u.mouse_event(MOUSE_UP.get(btn, 0x0004), 0, 0, 0, 0)
                elif kind == "wheel":
                    u.mouse_event(0x0800, 0, 0, int(ev.get("delta", 0)), 0)
            elif kind == "key":
                key = str(ev.get("key", ""))
                down = bool(ev.get("down", True))
                low = key.lower()
                if low in VK_MAP:
                    _keybd(VK_MAP[low], down)
                elif len(key) == 1:
                    m = _char_vk(key)
                    if m:
                        vk, shift, _, _ = m
                        if down and shift:
                            _keybd(0x10, True)
                        _keybd(vk, down)
                        if not down and shift:
                            _keybd(0x10, False)
            elif kind == "text":
                txt = str(ev.get("text", ""))
                if not txt:
                    continue
                if any(ord(ch) > 127 for ch in txt):
                    _paste_text(txt)
                else:
                    for ch in txt:
                        m = _char_vk(ch)
                        if m:
                            vk, shift, _, _ = m
                            if shift:
                                _keybd(0x10, True)
                            _keybd(vk, True)
                            _keybd(vk, False)
                            if shift:
                                _keybd(0x10, False)
                            time.sleep(0.012)
        except Exception as e:
            log("输入注入异常: %s" % e)


def capture_screens(fmt="PNG", max_w=1920, quality=90):
    if ImageGrab is None:
        raise RuntimeError("缺少 Pillow，无法截屏")
    rects = monitor_rects()
    shots = []
    if rects:
        for i, bbox in enumerate(rects):
            shots.append(("屏幕 %d" % (i + 1), ImageGrab.grab(bbox=bbox, all_screens=True)))
    else:
        shots.append(("屏幕 1", ImageGrab.grab(all_screens=True)))
    out = []
    for label, img in shots:
        if img.width > max_w:
            h = int(img.height * max_w / img.width)
            img = img.resize((max_w, h), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        if fmt == "JPEG":
            img.convert("RGB").save(buf, format="JPEG", quality=quality, optimize=False, subsampling=0)
        else:
            img.convert("RGB").save(buf, format="PNG", optimize=True)
        out.append({"label": label, "data": base64.b64encode(buf.getvalue()).decode("ascii")})
    return out


_live_gen = 0


def start_live(server, tid, fps, max_w=1920, quality=90):
    """开启连续实时画面推送（后台线程，按帧率上报 JPEG；连续失败自动降档保活）"""
    global _live_thread, _live_gen
    fps = max(1, min(5, int(fps or 2)))
    try:
        max_w = max(640, min(2560, int(max_w or 1920)))
    except (TypeError, ValueError):
        max_w = 1920
    try:
        quality = max(40, min(95, int(quality or 90)))
    except (TypeError, ValueError):
        quality = 90
    _live_stop.set()
    _live_gen += 1
    my_gen = _live_gen
    if _live_thread and _live_thread.is_alive():
        _live_thread.join(timeout=2)
    _live_stop.clear()
    interval = 1.0 / fps

    def _run():
        nonlocal max_w, quality
        log("开始实时画面推送: %d fps, 宽度<=%d, 质量=%d" % (fps, max_w, quality))
        fails = 0
        while not _live_stop.is_set() and _live_gen == my_gen:
            t0 = time.time()
            try:
                shots = capture_screens(fmt="JPEG", max_w=max_w, quality=quality)
                payload = {"terminal_id": tid,
                           "screens": [{"index": i, "label": s["label"], "data": s["data"]}
                                       for i, s in enumerate(shots)]}
                http_json(server + "/api/agent/live_frame", "POST", payload, timeout=4)
                fails = 0
            except Exception as e:
                fails += 1
                log("实时画面推送异常(%d): %s" % (fails, e))
                if fails >= 3:
                    # 网络或编码跟不上时自动降档，避免画面彻底卡死
                    if quality > 70:
                        quality = max(65, quality - 15)
                    elif max_w > 960:
                        max_w = max(960, int(max_w * 0.75))
                    log("实时画面自适应降档: 宽度<=%d, 质量=%d" % (max_w, quality))
                    fails = 0
            sleep_t = interval - (time.time() - t0)
            if sleep_t > 0:
                _live_stop.wait(sleep_t)
        log("已停止实时画面推送")

    _live_thread = threading.Thread(target=_run, daemon=True)
    _live_thread.start()


def stop_live():
    _live_stop.set()


def wake_screen():
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetThreadExecutionState(0x00000001 | 0x00000002 | 0x00000040)
        ctypes.windll.user32.mouse_event(0x0001, 1, 0, 0, 0)
        ctypes.windll.user32.mouse_event(0x0001, -1, 0, 0, 0)
    return "已发送唤醒信号"


def lock_screen():
    if sys.platform == "win32":
        ctypes.windll.user32.LockWorkStation()
        return "已执行锁屏"
    return "当前系统不支持锁屏"


def show_popup(message):
    def _run():
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo("终端审计系统 - 管理员提示", message)
            root.destroy()
        except Exception as e:
            log("弹窗失败: %s" % e)
    threading.Thread(target=_run, daemon=True).start()
    return "已弹出提示"


def list_processes():
    if psutil is None:
        return "缺少 psutil，无法获取进程列表"
    procs = []
    for p in psutil.process_iter(["pid", "name"]):
        try:
            info = p.info
            if info.get("name"):
                procs.append({"pid": info["pid"], "name": info["name"]})
        except Exception:
            pass
    return json.dumps(procs[:60], ensure_ascii=False)


def kill_process(pid):
    if psutil is None:
        return "缺少 psutil，无法结束进程"
    try:
        p = psutil.Process(int(pid))
        name = p.name()
        p.terminate()
        return "已结束进程 %s (PID %s)" % (name, pid)
    except Exception as e:
        return "结束进程失败: %s" % e


# ---------- 真实终端行为采集（无演示数据） ----------
_AI_PROCESS_KEYS = (
    "chatgpt", "claude", "copilot", "doubao", "deepseek", "kimi",
    "yuanbao", "tongyi", "qwen", "ollama", "lmstudio", "perplexity",
    "gemini", "ai_assistant", "cursor",
)
_SEEN_PROCS = {}
_SEEN_DRIVES = None
_SEEN_CONNS = set()
_SEEN_JOBS = set()
_AGENT_START = time.time()


def _is_public_ip(ip):
    try:
        parts = [int(x) for x in ip.split(".")]
        if len(parts) != 4:
            return False
        if parts[0] in (10, 127, 0) or parts[0] >= 224:
            return False
        if parts[0] == 172 and 16 <= parts[1] <= 31:
            return False
        if parts[0] == 192 and parts[1] == 168:
            return False
        if parts[0] == 169 and parts[1] == 254:
            return False
        if parts[0] == 100 and 64 <= parts[1] <= 127:
            return False
        return True
    except Exception:
        return False


def _collect_process_events():
    out = []
    if psutil is None:
        return out
    cur = {}
    for p in psutil.process_iter(["pid", "name", "create_time"]):
        try:
            info = p.info
            name = info.get("name") or ""
            if name:
                cur[name.lower()] = (info.get("pid"), name, info.get("create_time") or 0)
        except Exception:
            continue
    global _SEEN_PROCS
    if _SEEN_PROCS:
        for key, (pid, name, ct) in cur.items():
            if key in _SEEN_PROCS:
                continue
            # 只上报 Agent 启动后新出现的进程，避免首次采集刷屏
            if ct and ct < _AGENT_START - 60:
                continue
            out.append({"category": "进程启动", "action": "启动应用",
                        "target": "%s (PID %s)" % (name, pid), "risk": "正常",
                        "detail": "采集到终端新启动进程", "user": ""})
            if any(k in key for k in _AI_PROCESS_KEYS):
                out.append({"category": "AI 使用", "action": "AI 对话",
                            "target": name, "risk": "低危",
                            "detail": "检测到 AI 客户端进程启动，请关注敏感信息输入", "user": ""})
    _SEEN_PROCS = cur
    return out


def _collect_usb_events():
    out = []
    if sys.platform != "win32":
        return out
    k = ctypes.windll.kernel32
    k.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
    k.GetDriveTypeW.restype = ctypes.c_uint
    k.GetVolumeInformationW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint,
                                        ctypes.POINTER(ctypes.c_uint), ctypes.POINTER(ctypes.c_uint),
                                        ctypes.POINTER(ctypes.c_uint), ctypes.c_wchar_p, ctypes.c_uint]
    cur = set()
    for code in range(ord("A"), ord("Z") + 1):
        root = "%s:\\" % chr(code)
        try:
            if k.GetDriveTypeW(root) != 2:  # DRIVE_REMOVABLE
                continue
            buf = ctypes.create_unicode_buffer(256)
            k.GetVolumeInformationW(root, buf, 256, None, None, None, None, 0)
            label = buf.value.strip()
            cur.add((root, label))
        except Exception:
            continue
    global _SEEN_DRIVES
    if _SEEN_DRIVES is not None:
        for root, label in sorted(cur - _SEEN_DRIVES):
            out.append({"category": "USB 设备", "action": "接入设备",
                        "target": ("%s %s" % (label, root)).strip(), "risk": "中危",
                        "detail": "检测到可移动存储设备接入，请核实是否经审批", "user": ""})
        for root, label in sorted(_SEEN_DRIVES - cur):
            out.append({"category": "USB 设备", "action": "拔出设备",
                        "target": ("%s %s" % (label, root)).strip(), "risk": "正常",
                        "detail": "可移动存储设备已拔出", "user": ""})
    _SEEN_DRIVES = cur
    return out


def _collect_network_events():
    out = []
    if psutil is None:
        return out
    try:
        conns = psutil.net_connections(kind="tcp")
    except Exception:
        return out
    global _SEEN_CONNS
    found = []
    for c in conns:
        try:
            if c.status != "ESTABLISHED" or not c.raddr:
                continue
            ip, port = c.raddr.ip, c.raddr.port
            if not _is_public_ip(ip):
                continue
            name = "unknown"
            if c.pid:
                try:
                    name = psutil.Process(c.pid).name()
                except Exception:
                    pass
            key = (ip, port, name)
            if key in _SEEN_CONNS or key in found:
                continue
            found.append(key)
        except Exception:
            continue
    for ip, port, name in found[:3]:
        out.append({"category": "网络访问", "action": "公网外连",
                    "target": "%s:%d (%s)" % (ip, port, name), "risk": "低危",
                    "detail": "进程建立到公网地址的 TCP 连接", "user": ""})
    _SEEN_CONNS = set(list(_SEEN_CONNS)[-400:] + [k for k in found[:3]])
    return out


def _collect_print_events():
    out = []
    if sys.platform != "win32":
        return out
    try:
        sp = ctypes.windll.winspool

        class SYSTEMTIME(ctypes.Structure):
            _fields_ = [(x, ctypes.c_ushort) for x in
                        ("wYear", "wMonth", "wDayOfWeek", "wDay", "wHour",
                         "wMinute", "wSecond", "wMilliseconds")]

        class PRINTER_INFO_1W(ctypes.Structure):
            _fields_ = [("Flags", ctypes.c_uint32), ("pDescription", ctypes.c_wchar_p),
                        ("pName", ctypes.c_wchar_p), ("pComment", ctypes.c_wchar_p)]

        class JOB_INFO_1W(ctypes.Structure):
            _fields_ = [("JobId", ctypes.c_uint32), ("pPrinterName", ctypes.c_wchar_p),
                        ("pMachineName", ctypes.c_wchar_p), ("pUserName", ctypes.c_wchar_p),
                        ("pDocument", ctypes.c_wchar_p), ("pDatatype", ctypes.c_wchar_p),
                        ("pDevMode", ctypes.c_void_p), ("Status", ctypes.c_uint32),
                        ("Priority", ctypes.c_uint32), ("Position", ctypes.c_uint32),
                        ("TotalPages", ctypes.c_uint32), ("PagesPrinted", ctypes.c_uint32),
                        ("Submitted", SYSTEMTIME)]

        sp.EnumPrintersW.argtypes = [ctypes.c_uint32, ctypes.c_wchar_p, ctypes.c_uint32,
                                     ctypes.c_void_p, ctypes.c_uint32,
                                     ctypes.POINTER(ctypes.c_uint32), ctypes.POINTER(ctypes.c_uint32)]
        needed = ctypes.c_uint32()
        count = ctypes.c_uint32()
        sp.EnumPrintersW(2, None, 1, None, 0, ctypes.byref(needed), ctypes.byref(count))
        if needed.value <= 0 or needed.value > 4 * 1024 * 1024:
            return out
        buf = ctypes.create_string_buffer(needed.value)
        if not sp.EnumPrintersW(2, None, 1, buf, needed.value, ctypes.byref(needed), ctypes.byref(count)):
            return out
        printers = ctypes.cast(buf, ctypes.POINTER(PRINTER_INFO_1W))
        sp.OpenPrinterW.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]
        sp.EnumJobsW.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
                                 ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32),
                                 ctypes.POINTER(ctypes.c_uint32)]
        sp.ClosePrinter.argtypes = [ctypes.c_void_p]
        for i in range(min(count.value, 16)):
            pname = printers[i].pName
            if not pname:
                continue
            handle = ctypes.c_void_p()
            if not sp.OpenPrinterW(pname, ctypes.byref(handle), None):
                continue
            try:
                need = ctypes.c_uint32()
                cnt = ctypes.c_uint32()
                sp.EnumJobsW(handle, 0, 1, 1, None, 0, ctypes.byref(need), ctypes.byref(cnt))
                if need.value <= 0 or need.value > 4 * 1024 * 1024:
                    continue
                jbuf = ctypes.create_string_buffer(need.value)
                if not sp.EnumJobsW(handle, 0, 1, 1, jbuf, need.value, ctypes.byref(need), ctypes.byref(cnt)):
                    continue
                jobs = ctypes.cast(jbuf, ctypes.POINTER(JOB_INFO_1W))
                for j in range(min(cnt.value, 16)):
                    item = jobs[j]
                    doc = item.pDocument or "未命名文档"
                    key = (pname, item.JobId, doc)
                    if key in _SEEN_JOBS:
                        continue
                    _SEEN_JOBS.add(key)
                    if len(_SEEN_JOBS) > 400:
                        _SEEN_JOBS.clear()
                    out.append({"category": "打印监控", "action": "打印作业",
                                "target": "%s / %s / %d 页" % (pname, doc, item.TotalPages or 0),
                                "risk": "低危", "detail": "打印用户 %s" % (item.pUserName or "-"),
                                "user": item.pUserName or ""})
            finally:
                sp.ClosePrinter(handle)
    except Exception:
        pass
    return out


def collect_events(server, tid):
    evs = []
    evs.extend(_collect_process_events())
    evs.extend(_collect_usb_events())
    evs.extend(_collect_network_events())
    evs.extend(_collect_print_events())
    if not evs:
        return
    payload = [dict(e, terminal_id=tid, created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
               for e in evs[:12]]
    try:
        http_json(server + "/api/agent/events", "POST", payload, timeout=10)
        for e in payload:
            log("采集事件: %s / %s / %s" % (e["category"], e["action"], e["target"][:60]))
    except Exception as e:
        log("事件上报失败: %s" % e)


# ---------- 真实健康采集与自动自愈（白名单动作，无演示数据） ----------
_HEALTH_SERVICES = ("Dnscache", "LanmanWorkstation", "Spooler")
_PROTECTED_PROCS = (
    "system", "idle", "csrss.exe", "wininit.exe", "services.exe", "lsass.exe",
    "smss.exe", "winlogon.exe", "svchost.exe", "dwm.exe", "explorer.exe",
    "终端审计agent.exe", "endpointagent.exe", "system idle process",
)


def _dec(res):
    raw = (res.stdout or b"") + (res.stderr or b"")
    if isinstance(raw, str):
        return raw
    return raw.decode("gbk", "replace")


def _run_cmd(args, timeout=12):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    try:
        p = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=flags)
        return p.returncode, _dec(p)
    except Exception as e:
        return -1, str(e)


def _dir_size(path, older_than=0, max_files=25000):
    total = 0
    count = 0
    cutoff = time.time() - older_than if older_than else 0
    for root, dirs, files in os.walk(path, topdown=True, onerror=lambda e: None):
        dirs[:] = [d for d in dirs if d.lower() not in ("system32", "syswow64")]
        for fn in files:
            fp = os.path.join(root, fn)
            try:
                st = os.stat(fp)
                if cutoff and st.st_mtime > cutoff:
                    continue
                total += st.st_size
                count += 1
                if count >= max_files:
                    return total, count
            except OSError:
                continue
    return total, count


def _temp_dirs():
    out = []
    for p in (os.environ.get("TEMP"), os.environ.get("TMP"),
              os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Temp")):
        if p and os.path.isdir(p) and p.lower() not in [x.lower() for x in out]:
            out.append(p)
    return out


def _service_states():
    states = {}
    for svc in _HEALTH_SERVICES:
        if sys.platform != "win32":
            continue
        code, txt = _run_cmd(["sc", "query", svc], timeout=4)
        up = txt.upper()
        if "DISABLED" in up or "START_TYPE_DISABLED" in up or "1060" in txt:
            continue  # 管理员主动禁用或未安装的服务不算异常
        if "RUNNING" in up:
            states[svc] = "RUNNING"
        elif "STOPPED" in up:
            states[svc] = "STOPPED"
    return states, sum(1 for v in states.values() if v == "STOPPED")


def _top_processes(limit=5):
    if psutil is None:
        return []
    try:
        psutil.cpu_percent(interval=None)
        time.sleep(0.25)
        cores = max(1, psutil.cpu_count() or 1)
        items = []
        for p in psutil.process_iter(["pid", "name", "memory_percent"]):
            try:
                info = p.info
                name = info.get("name") or ""
                cpu = p.cpu_percent(interval=None) / cores
                mem = float(info.get("memory_percent") or 0)
                items.append({"pid": info["pid"], "name": name,
                              "cpu": round(cpu, 1), "mem": round(mem, 1)})
            except Exception:
                continue
        items.sort(key=lambda x: x["cpu"] + x["mem"], reverse=True)
        return items[:limit]
    except Exception:
        return []


def collect_health(server_url=None, report=True, tid=""):
    """采集真实终端健康指标并上报（CPU/内存/磁盘/服务/网络/临时文件）"""
    if psutil is None:
        return None
    try:
        psutil.cpu_percent(interval=0.2)
        cpu = round(float(psutil.cpu_percent(interval=0.3)), 1)
        mem = round(float(psutil.virtual_memory().percent), 1)
        sysdrive = os.environ.get("SystemDrive", "C:") + "\\"
        du = psutil.disk_usage(sysdrive)
        disk_used = round(float(du.percent), 1)
        disk_free_gb = round(du.free / (1024.0 ** 3), 2)
        temp_bytes = sum(_dir_size(d)[0] for d in _temp_dirs())
        temp_size_gb = round(temp_bytes / (1024.0 ** 3), 2)
        uptime_hours = round((time.time() - psutil.boot_time()) / 3600.0, 1)
        services, issues = _service_states()
        net_ok = 1
        if server_url:
            try:
                u = urllib.parse.urlparse(server_url)
                with socket.create_connection((u.hostname, u.port or 80), timeout=2):
                    pass
            except Exception:
                net_ok = 0
        payload = {
            "terminal_id": tid or os.environ.get("EA_TERMINAL_ID", ""),
            "cpu": cpu, "mem": mem, "disk_used": disk_used,
            "disk_free_gb": disk_free_gb, "temp_size_gb": temp_size_gb,
            "uptime_hours": uptime_hours, "net_ok": net_ok,
            "service_issues": issues, "top_processes": json.dumps(_top_processes(), ensure_ascii=False),
            "services": json.dumps(services, ensure_ascii=False),
            "agent_version": VERSION,
            "collected_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        if report and server_url:
            http_json(server_url + "/api/agent/health", "POST", payload, timeout=10)
        return payload
    except Exception as e:
        log("健康采集异常: %s" % e)
        return None


def _clean_temp_files(older_than=86400):
    """仅清理临时目录 24 小时前的普通文件，跳过占用中的文件，返回 (释放字节, 文件数)"""
    freed = 0
    files = 0
    for d in _temp_dirs():
        for root, dirs, names in os.walk(d, topdown=True, onerror=lambda e: None):
            dirs[:] = [x for x in dirs if x.lower() not in ("system32", "syswow64")]
            for fn in names:
                fp = os.path.join(root, fn)
                try:
                    st = os.stat(fp)
                    if time.time() - st.st_mtime < older_than:
                        continue
                    os.remove(fp)
                    freed += st.st_size
                    files += 1
                    if files >= 3000:
                        return freed, files
                except OSError:
                    continue
    # 清空回收站（SHEmptyRecycleBinW 静默模式）
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 0x00000001 | 0x00000002 | 0x00000004)
        except Exception:
            pass
    return freed, files


def auto_fix_action(server, tid, action, params):
    """白名单自愈动作，返回 (ok, detail, before, after)"""
    before = {}
    after = {}
    if action == "clean_temp":
        b = sum(_dir_size(d)[0] for d in _temp_dirs())
        du = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\") if psutil else None
        before = {"temp_gb": round(b / (1024.0 ** 3), 2),
                  "disk_free_gb": round(du.free / (1024.0 ** 3), 2) if du else None}
        freed, files = _clean_temp_files()
        a = sum(_dir_size(d)[0] for d in _temp_dirs())
        du2 = psutil.disk_usage(os.environ.get("SystemDrive", "C:") + "\\") if psutil else None
        after = {"temp_gb": round(a / (1024.0 ** 3), 2),
                 "disk_free_gb": round(du2.free / (1024.0 ** 3), 2) if du2 else None}
        ok = freed > 0 or files > 0 or (before["disk_free_gb"] or 0) >= 10
        detail = "清理 %d 个旧临时文件，释放 %s；临时目录 %s → %s，系统盘可用 %s → %s GB" % (
            files, human_bytes(freed), before["temp_gb"], after["temp_gb"],
            before["disk_free_gb"], after["disk_free_gb"])
        return ok, detail, before, after

    if action == "flush_dns":
        code, txt = _run_cmd(["ipconfig", "/flushdns"], timeout=15)
        ok = code == 0
        after = {"dns_flushed": ok}
        return ok, ("DNS 缓存已刷新" if ok else "刷新 DNS 失败: " + txt[-200:]), before, after

    if action == "restart_service":
        states, issues = _service_states()
        before = {"service_issues": issues, "services": states}
        target = str(params.get("service") or "").strip()
        targets = [target] if target in _HEALTH_SERVICES else [s for s, v in states.items() if v == "STOPPED"]
        if not targets:
            return True, "关键服务均正常运行，无需重启", before, before
        done = []
        for svc in targets:
            _run_cmd(["sc", "start", svc], timeout=12)
            done.append(svc)
        time.sleep(1)
        states2, issues2 = _service_states()
        after = {"service_issues": issues2, "services": states2}
        ok = issues2 < issues
        return ok, "已尝试恢复服务 %s；异常服务数 %d → %d" % (", ".join(done), issues, issues2), before, after

    if action == "diagnose_processes":
        procs = _top_processes(5)
        top = procs[0] if procs else {}
        before = {"top_process": top.get("name", ""), "cpu": top.get("cpu", 0), "mem": top.get("mem", 0)}
        msg = ("终端性能诊断：当前资源占用较高，占用最高进程为 %s (CPU %s%%, 内存 %s%%)。"
               "如持续卡顿请联系 IT 维护人员；系统未自动结束您的业务进程。" %
               (top.get("name", "未知"), top.get("cpu", 0), top.get("mem", 0)))
        show_popup(msg)
        return True, msg + " · Top: " + json.dumps(procs[:3], ensure_ascii=False), before, before

    if action == "kill_top_process":
        procs = _top_processes(8)
        cand = None
        for p in procs:
            if p["name"].lower() not in _PROTECTED_PROCS and p["pid"] != os.getpid():
                cand = p
                break
        if not cand:
            return False, "未找到可安全结束的高占用非系统进程", {}, {}
        before = {"pid": cand["pid"], "name": cand["name"], "cpu": cand["cpu"], "mem": cand["mem"]}
        res = kill_process(cand["pid"])
        ok = "已结束进程" in res
        after = {"killed": ok, "pid": cand["pid"]}
        return ok, res, before, after

    if action == "reconnect":
        try:
            http_json(server + "/api/agent/heartbeat", "POST", {"id": tid}, timeout=8)
            return True, "已重新向控制台发起心跳注册", {}, {}
        except Exception as e:
            return False, "重连失败: " + str(e), {}, {}

    return False, "不支持的自愈动作: " + str(action), {}, {}


def human_bytes(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return "%.0f %s" % (n, unit) if unit == "B" else "%.1f %s" % (n, unit)
        n /= 1024
    return "0 B"


def http_download(url, dest, timeout=300):
    """流式下载安装包，避免整包驻留内存"""
    req = urllib.request.Request(url, headers={"User-Agent": "EndpointAuditAgent/" + VERSION})
    with _DIRECT_OPENER.open(req, timeout=timeout) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(262144)
            if not chunk:
                break
            f.write(chunk)
    return os.path.getsize(dest)


def _report_dispatch(server, did, status, result=""):
    if not did:
        return
    try:
        http_json(server + "/api/agent/software_progress", "POST",
                  {"dispatch_id": did, "status": status, "result": result}, timeout=8)
    except Exception:
        pass


def _run_installer(cmd_line, timeout=600):
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
    p = subprocess.Popen(cmd_line, shell=False, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, creationflags=flags)
    try:
        out, _ = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        p.kill()
        try:
            out, _ = p.communicate(timeout=10)
        except Exception:
            out = b""
        return False, "安装超时（超过 %d 秒）" % timeout
    text = (out or b"").decode("utf-8", "replace")[-500:].strip()
    return p.returncode == 0, ("exit=%d" % p.returncode) + ((" · " + text) if text else "")


def install_software(server, tid, cmd, params):
    """下载管理员上传的软件包并执行静默安装，返回 (status, result)"""
    did = params.get("dispatch_id")
    sid = params.get("software_id")
    token = params.get("download_token", "")
    fname = os.path.basename(str(params.get("file_name") or "package.exe"))
    safe = re.sub(r"[^\w.\-]", "_", fname)[:120] or "package.exe"
    dl_dir = os.path.join(DATA_DIR, "Downloads")
    os.makedirs(dl_dir, exist_ok=True)
    dest = os.path.join(dl_dir, "%s_%s" % (re.sub(r"[^\w.\-]", "_", str(tid))[:24], safe))
    _report_dispatch(server, did, "下载中", "正在从控制台下载安装包")
    url = "%s/api/software/download/%s?token=%s" % (server, sid, urllib.parse.quote(str(token)))
    size = http_download(url, dest)
    expect = str(params.get("sha256") or "").strip().lower()
    if expect:
        h = hashlib.sha256()
        with open(dest, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        if h.hexdigest() != expect:
            return "failed", "安装包校验失败（SHA256 不匹配）"
    _report_dispatch(server, did, "安装中", "下载完成（%s），正在静默安装" % human_bytes(size))
    ext = os.path.splitext(dest)[1].lower()
    args = str(params.get("install_args") or "").strip()
    if ext == ".zip":
        target = os.path.join(DATA_DIR, "Software", os.path.splitext(safe)[0])
        os.makedirs(target, exist_ok=True)
        root = os.path.abspath(target)
        with zipfile.ZipFile(dest) as z:
            for info in z.infolist():
                out = os.path.abspath(os.path.join(root, info.filename))
                if not out.startswith(root + os.sep):
                    raise RuntimeError("压缩包包含非法路径")
            z.extractall(root)
        setup = None
        for cand in ("setup.exe", "install.exe", "Setup.exe", "Install.exe"):
            p = os.path.join(root, cand)
            if os.path.isfile(p):
                setup = p
                break
        if not setup:
            return "done", "已解压到 %s（无需额外安装程序）" % target
        cmd_line = '"%s" %s' % (setup, args)
    elif ext == ".msi":
        cmd_line = 'msiexec.exe /i "%s" %s' % (dest, args or "/qn /norestart")
    elif ext == ".ps1":
        cmd_line = 'powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%s" %s' % (dest, args)
    elif ext == ".jar":
        cmd_line = 'java -jar "%s" %s' % (dest, args)
    elif ext in (".exe", ".bat", ".cmd", ".msix", ".appx"):
        cmd_line = '"%s" %s' % (dest, args if ext in (".bat", ".cmd") else (args or "/S"))
    else:
        return "failed", "不支持的安装包格式: " + ext
    ok, detail = _run_installer(cmd_line)
    return ("done" if ok else "failed"), ("安装成功 · " if ok else "安装失败 · ") + detail


def execute(server, tid, cmd):
    ctype = cmd["type"]
    params = {}
    try:
        params = json.loads(cmd.get("params") or "{}")
    except Exception:
        pass
    log("执行指令 #%s %s" % (cmd["id"], ctype))
    result, screenshots, status = "", [], "done"
    try:
        if ctype in ("screenshot", "screen_refresh"):
            screenshots = capture_screens()
            result = "已回传 %d 路屏幕画面" % len(screenshots)
        elif ctype == "live_start":
            start_live(server, tid, params.get("fps", 2),
                       params.get("max_w", 1920), params.get("quality", 90))
            result = "已开启实时画面推送 (%s fps, 质量 %s)" % (params.get("fps", 2), params.get("quality", 90))
        elif ctype == "live_stop":
            stop_live()
            result = "已停止实时画面推送"
        elif ctype == "lock_screen":
            result = lock_screen()
        elif ctype == "wake":
            result = wake_screen()
        elif ctype == "popup":
            result = show_popup(params.get("message", "管理员提示"))
        elif ctype == "processes":
            result = list_processes()
        elif ctype == "kill_process":
            result = kill_process(params.get("pid", 0))
        elif ctype in ("remote_start", "remote_desktop"):
            fps = max(2, min(5, int(params.get("fps", 3))))
            start_live(server, tid, fps, params.get("max_w", 1920), params.get("quality", 90))
            _remote_active.set()
            result = "已开启远程桌面控制（可点击画面、键鼠操作，%d fps）" % fps
        elif ctype == "remote_stop":
            _remote_active.clear()
            stop_live()
            result = "已结束远程桌面控制"
        elif ctype == "unlock_screen":
            status, result = "failed", "解锁需终端用户现场确认，策略不允许远程解锁"
        elif ctype == "health_collect":
            h = collect_health(server, True, tid)
            result = ("健康巡检完成：CPU %s%% · 内存 %s%% · 系统盘可用 %sGB"
                      % (h["cpu"], h["mem"], h["disk_free_gb"])) if h else "健康采集失败"
        elif ctype == "auto_fix":
            action = str(params.get("action") or "")
            ok, detail, before, after = auto_fix_action(server, tid, action, params)
            status = "done" if ok else "failed"
            h = collect_health(server, True, tid)
            keys = ("cpu", "mem", "disk_free_gb", "temp_size_gb", "service_issues", "net_ok")
            result = json.dumps({"ok": ok, "action": action, "detail": detail,
                                 "before": before, "after": after,
                                 "metrics": {k: h[k] for k in keys} if h else {}},
                                ensure_ascii=False)
        elif ctype == "software_install":
            def _install_job():
                st, res = install_software(server, tid, cmd, params)
                try:
                    http_json(server + "/api/agent/result", "POST",
                              {"command_id": cmd["id"], "terminal_id": tid,
                               "status": st, "result": res}, timeout=25)
                except Exception as e:
                    log("软件安装结果回传失败: %s" % e)
                _report_dispatch(server, params.get("dispatch_id"),
                                 "安装成功" if st == "done" else "安装失败", res)
                log("软件安装完成 #%s: %s" % (cmd["id"], res[:120]))
            threading.Thread(target=_install_job, daemon=True).start()
            return
        else:
            status, result = "failed", "未知指令: " + ctype
    except Exception as e:
        status, result = "failed", str(e)
    payload = {"command_id": cmd["id"], "terminal_id": tid, "status": status, "result": result}
    if screenshots:
        payload["screenshots"] = screenshots
    http_json(server + "/api/agent/result", "POST", payload, timeout=25)
    log("指令 #%s 完成: %s" % (cmd["id"], result[:80]))


def main():
    cfg = load_config()
    ap = argparse.ArgumentParser(description="终端审计系统 Agent")
    ap.add_argument("--server", default=cfg.get("server", "http://127.0.0.1:8765"))
    ap.add_argument("--id", default=cfg.get("id", ""))
    ap.add_argument("--name", default=cfg.get("name", ""))
    ap.add_argument("--department", default=cfg.get("department", "未分组"))
    ap.add_argument("--interval", type=int, default=int(cfg.get("interval", 3)))
    ap.add_argument("--install-autostart", action="store_true", help="写入开机自启并运行")
    args = ap.parse_args()

    if not single_instance():
        log("Agent 已在运行，退出重复实例")
        return
    if args.install_autostart:
        install_autostart()

    def candidates():
        raw = cfg.get("servers") or args.server
        if isinstance(raw, str):
            raw = [raw]
        out = []
        for s in [args.server] + list(raw or []):
            if isinstance(s, str):
                s = s.strip().rstrip("/")
                if s and s not in out:
                    out.append(s)
        return out

    def register_any(info):
        """按配置顺序尝试所有控制台地址，返回第一个可用的地址"""
        for s in candidates():
            try:
                http_json(s + "/api/agent/register", "POST", info, timeout=5)
                return s
            except Exception:
                continue
        return None

    tid = args.id or platform.node()
    name = args.name or os.environ.get("USERNAME") or os.environ.get("USER") or tid
    login_user = os.environ.get("USERNAME") or os.environ.get("USER") or "Admin"
    os_name = platform.platform()
    first_host = candidates()[0].split("//")[-1].split("/")[0].split(":")[0]
    ip = local_ip(first_host)

    info = {
        "id": tid, "name": name, "computer_name": platform.node(),
        "login_user": login_user, "ip": ip, "os": os_name,
        "agent_version": VERSION, "monitors": monitor_count(),
        "screen_rects": screen_rects(),
        "department": args.department, "policy": "默认终端策略",
    }
    log("启动 Agent v%s | %s | %s | %s" % (VERSION, tid, ip, os_name))
    log("候选控制台: %s" % ", ".join(candidates()))

    server = None
    while True:
        server = register_any(info)
        if server:
            log("注册成功，终端 ID: %s | 控制台: %s" % (tid, server))
            break
        log("等待控制台...（所有候选地址暂不可达）")
        time.sleep(5)

    def _event_loop():
        while True:
            time.sleep(15)
            try:
                collect_events(server, tid)
            except Exception as e:
                log("行为采集异常: %s" % e)

    threading.Thread(target=_event_loop, daemon=True).start()

    def _health_loop():
        while True:
            time.sleep(60)
            try:
                collect_health(server, True, tid)
            except Exception as e:
                log("健康上报异常: %s" % e)

    threading.Thread(target=_health_loop, daemon=True).start()
    collect_health(server, True, tid)

    fails = 0
    last_hb = 0.0
    while True:
        try:
            # DHCP 环境：每次心跳刷新本机 IP，后台台账自动跟随变化（至少每 3 秒一次）
            now = time.time()
            if now - last_hb >= 3:
                ip = local_ip(server.split("//")[-1].split("/")[0].split(":")[0])
                http_json(server + "/api/agent/heartbeat", "POST",
                          {"id": tid, "ip": ip, "os": os_name, "login_user": login_user,
                           "monitors": monitor_count(), "screen_rects": screen_rects()})
                last_hb = now
            res = http_json(server + "/api/agent/poll?id=" + urllib.parse.quote(tid))
            for cmd in res.get("commands", []):
                execute(server, tid, cmd)
            if res.get("remote_active") or _remote_active.is_set():
                # 远程桌面控制期间高频拉取输入事件，保证键鼠操作响应
                inp = http_json(server + "/api/agent/input?id=" + urllib.parse.quote(tid), timeout=5)
                if inp.get("active"):
                    _remote_active.set()
                else:
                    _remote_active.clear()
                if inp.get("events"):
                    apply_input_events(inp["events"])
                fails = 0
                time.sleep(0.12)
                continue
            fails = 0
        except Exception as e:
            fails += 1
            log("轮询异常: %s" % e)
            # 控制台 IP 变化后，周期性重新探测备用地址
            if fails >= 3 and len(candidates()) > 1:
                found = register_any(info)
                if found and found != server:
                    server = found
                    log("已切换到控制台: " + server)
                fails = 0
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
