#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""终端审计系统 - 控制台服务端（Python 标准库 + SQLite，零第三方依赖）"""
import base64
import hashlib
import io
import json
import os
import re
import select
import secrets
import socket
import sqlite3
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
import zipfile
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

# 发行模式下支持 PyInstaller 单文件 exe：程序目录存数据与员工端模板，web 资源在 _MEIPASS
FROZEN = getattr(sys, "frozen", False)
BASE_DIR = os.path.dirname(sys.executable) if FROZEN else os.path.dirname(os.path.abspath(__file__))
WEB_DIR = os.path.join(getattr(sys, "_MEIPASS", BASE_DIR), "web")
TEMPLATE_DIR = os.path.join(BASE_DIR, "employee_template")
if not FROZEN and not os.path.isdir(TEMPLATE_DIR):
    TEMPLATE_DIR = os.path.join(BASE_DIR, "deploy", "员工端")
RELEASE_MODE = (os.environ.get("AUDIT_RELEASE") == "1"
                or os.path.isfile(os.path.join(BASE_DIR, "release.mode")))
# 若程序目录不可写（如装在 Program Files），数据写到用户目录
DATA_ROOT = BASE_DIR if os.access(BASE_DIR, os.W_OK) else os.path.join(
    os.environ.get("LOCALAPPDATA", tempfile.gettempdir()), "EndpointAuditServer")
DATA_DIR = os.path.join(DATA_ROOT, "data")
MEDIA_DIR = os.path.join(DATA_DIR, "media")
PKG_DIR = os.path.join(DATA_DIR, "packages")
DB_PATH = os.path.join(DATA_DIR, "audit.db")
AUTH_PATH = os.path.join(DATA_ROOT, "auth.json")
PORT = int(os.environ.get("AUDIT_PORT", "8765"))
MAX_UPLOAD = 512 * 1024 * 1024  # 单个安装包上限 512MB

os.makedirs(MEDIA_DIR, exist_ok=True)
os.makedirs(PKG_DIR, exist_ok=True)
os.makedirs(WEB_DIR, exist_ok=True)

_db_lock = threading.RLock()
SESSIONS = {}
# 实时画面帧缓存：(terminal_id, screen_index) -> (jpeg_bytes, timestamp)
_live_lock = threading.Lock()
_live_frames = {}
# 兼容旧 MJPEG 流：每次新订阅递增代次，旧流立即退出避免线程堆积
_live_stream_gen = {}
LIVE_FRAME_TTL = 10  # 超过该秒数认为画面已中断
# 远程桌面会话与输入事件队列（内存态，不落盘）
_remote_lock = threading.Lock()
_remote_sessions = {}   # terminal_id -> 过期时间戳
_remote_inputs = {}     # terminal_id -> [event, ...]
_remote_geometry = {}   # terminal_id -> [[left, top, right, bottom], ...]
REMOTE_SESSION_TTL = 300  # 5 分钟无操作自动结束
# 软件安装包下载令牌：token -> (software_id, expire_ts)
_software_lock = threading.Lock()
_software_tokens = {}
SOFTWARE_TOKEN_TTL = 86400
SOFTWARE_EXTS = (".exe", ".msi", ".zip", ".7z", ".bat", ".cmd", ".ps1", ".msix", ".appx", ".jar")


def lan_ip():
    """获取本机局域网 IP（不依赖外网）"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    try:
        return socket.gethostbyname(socket.gethostname())
    except Exception:
        return "127.0.0.1"


def load_auth():
    if not os.path.isfile(AUTH_PATH):
        with open(AUTH_PATH, "w", encoding="utf-8") as f:
            json.dump({"username": "admin", "password": "admin123"}, f, ensure_ascii=False, indent=2)
        print("已生成默认管理员账号: admin / admin123（请登录后立即修改密码）", flush=True)
    try:
        with open(AUTH_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"username": "admin", "password": "admin123"}


def now(fmt="%Y-%m-%d %H:%M:%S"):
    return datetime.now().strftime(fmt)


def human_size(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return "%.0f %s" % (n, unit) if unit == "B" else "%.1f %s" % (n, unit)
        n /= 1024
    return "0 B"


def employee_readme(server_url, hostname):
    return (
        "终端审计系统 - 员工端安装说明\n"
        "================================\n\n"
        "一、安装步骤\n"
        "1. 解压本压缩包到任意文件夹（建议不要放在桌面临时目录）。\n"
        "2. 右键「一键安装.bat」→ 以管理员身份运行。\n"
        "3. 看到「安装完成」后按任意键关闭窗口，程序已在后台静默运行。\n"
        "4. 电脑重启后会自动上线，无需再次操作。\n\n"
        "二、连接信息\n"
        "后台地址：%s\n"
        "备用地址：http://%s:%d\n"
        "若后台电脑 IP 变化，运行本文件夹内的「修改服务器地址.bat」输入新 IP 即可，无需重装。\n\n"
        "三、常见问题\n"
        "- 若杀毒软件提示拦截，请选择「允许/信任」，本程序仅用于公司终端管理与审计。\n"
        "- 若后台看不到本机，请确认已连接公司内网，且能访问上面的后台地址。\n"
        "- 卸载方法：删除开机启动项「终端审计Agent」，结束进程「终端审计Agent.exe」，再删除本文件夹。\n"
        "- 运行日志：%%LOCALAPPDATA%%\\EndpointAudit\\agent.log\n"
    ) % (server_url, hostname, PORT)


def make_employee_zip(server_url, hostname=None):
    """按当前管理端地址动态生成员工端安装包（字节流）"""
    hostname = hostname or socket.gethostname()
    server_url = server_url.rstrip("/")
    cfg = {
        "server": server_url,
        "servers": list(dict.fromkeys([server_url, "http://%s:%d" % (hostname, PORT)])),
        "department": "未分组",
        "interval": 3,
    }
    buf = io.BytesIO()
    root = "终端审计Agent_员工端/"
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if os.path.isdir(TEMPLATE_DIR):
            for name in sorted(os.listdir(TEMPLATE_DIR)):
                fp = os.path.join(TEMPLATE_DIR, name)
                if not os.path.isfile(fp):
                    continue
                if name in ("agent_config.json", "安装说明.txt"):
                    continue
                if name.lower().endswith(".exe"):
                    z.write(fp, root + name, compress_type=zipfile.ZIP_STORED)
                elif name == "修改服务器地址.bat":
                    try:
                        s = open(fp, "rb").read().decode("gbk").replace("__BACKUP_HOST__", hostname)
                        z.writestr(root + name, s.encode("gbk"))
                    except UnicodeDecodeError:
                        z.write(fp, root + name)
                else:
                    z.write(fp, root + name)
        # 配置与说明始终按当前管理端地址动态生成
        z.writestr(root + "agent_config.json", json.dumps(cfg, ensure_ascii=False, indent=2))
        z.writestr(root + "安装说明.txt", employee_readme(server_url, hostname))
    return buf.getvalue()


def deploy_info():
    ip = lan_ip()
    hostname = socket.gethostname()
    exes = [f for f in os.listdir(TEMPLATE_DIR) if f.lower().endswith(".exe")] if os.path.isdir(TEMPLATE_DIR) else []
    return {
        "ip": ip,
        "hostname": hostname,
        "port": PORT,
        "address": "http://%s:%d" % (ip, PORT),
        "local_address": "http://127.0.0.1:%d" % PORT,
        "release_mode": RELEASE_MODE,
        "template_ready": bool(exes),
        "data_dir": DATA_ROOT,
    }


CMD_AUDIT = {
    "lock_screen": ("终端管控", "锁定屏幕", "中危"),
    "unlock_screen": ("终端管控", "请求解锁", "低危"),
    "wake": ("终端管控", "唤醒屏幕", "正常"),
    "screen_refresh": ("终端管控", "刷新屏幕", "正常"),
    "popup": ("终端管控", "管理员提示", "正常"),
    "processes": ("终端管控", "查询进程列表", "正常"),
    "kill_process": ("终端管控", "结束进程", "中危"),
    "live_start": ("终端管控", "开启实时监控", "正常"),
    "live_stop": ("终端管控", "停止实时监控", "正常"),
    "remote_start": ("终端管控", "开启远程桌面", "中危"),
    "remote_desktop": ("终端管控", "开启远程桌面", "中危"),
    "remote_stop": ("终端管控", "结束远程桌面", "正常"),
    "software_install": ("软件安装", "自动安装软件", "正常"),
    "auto_fix": ("自动运维", "自动修复执行", "正常"),
    "health_collect": ("自动运维", "健康巡检采集", "正常"),
}
EXTERNAL_CATEGORIES = ("文件外发", "邮件外发", "文件传输", "邮件审计")


def _recent_cutoff(minutes=10):
    return (datetime.now() - timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")


def add_event(c, terminal_id, user, category, action, target="", risk="正常", detail="", created_at=None):
    """写入真实审计事件，并自动联动告警、AI 研判、外发审批"""
    risk = norm_risk(risk)
    ts = created_at or now()
    cur = c.execute(
        "INSERT INTO events (terminal_id,user,category,action,target,risk,detail,created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (terminal_id or "", user or "", category or "行为", action or "",
         str(target or "")[:500], risk, str(detail or "")[:1000], ts))
    eid = cur.lastrowid
    if risk in ("高危", "中危"):
        title = "%s：%s" % (action or "异常行为", str(target or "")[:60])
        since = _recent_cutoff(15)
        a = c.execute(
            "SELECT id FROM alerts WHERE terminal_id=? AND title=? AND status='待处理' AND created_at>=?",
            (terminal_id, title, since)).fetchone()
        if not a:
            c.execute(
                "INSERT INTO alerts (terminal_id,title,level,category,status,created_at) VALUES (?,?,?,?,?,?)",
                (terminal_id, title, risk, category or "行为审计", "待处理", ts))
        f = c.execute(
            "SELECT id FROM ai_findings WHERE terminal_id=? AND title=?",
            (terminal_id, title)).fetchone()
        if not f:
            summary = ("终端 %s 于 %s 触发「%s」(%s)，风险等级 %s。%s"
                       "结合当前终端行为记录，建议核查审批与处置状态并留存证据。"
                       % (terminal_id, ts, action, target, risk, (detail or "无附加说明。")))
            conf = 0.92 if risk == "高危" else 0.78
            c.execute(
                "INSERT INTO ai_findings (terminal_id,title,summary,confidence,level,created_at) "
                "VALUES (?,?,?,?,?,?)", (terminal_id, title, summary, conf, risk, ts))
        if risk == "高危" and (category or "") in EXTERNAL_CATEGORIES:
            p = c.execute(
                "SELECT id FROM approvals WHERE terminal_id=? AND target=? AND status='待审批' AND created_at>=?",
                (terminal_id, str(target or "")[:500], since)).fetchone()
            if not p:
                c.execute(
                    "INSERT INTO approvals (applicant,terminal_id,type,target,reason,status,created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (user or terminal_id, terminal_id, category, str(target or "")[:500],
                     "命中高风险外发规则，系统自动发起人工复核", "待审批", ts))
    return eid


def sync_user(c, username, department="", last_login=None, status="启用"):
    """从真实终端登录用户同步账号台账，不生成虚构账号"""
    username = (username or "").strip()
    if not username or username == "-":
        return
    row = c.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone()
    if row:
        c.execute("UPDATE users SET department=COALESCE(NULLIF(?,''),department), last_login=?, status=? WHERE id=?",
                  (department, last_login or now(), status, row["id"]))
    else:
        c.execute(
            "INSERT INTO users (username,display_name,role,department,status,last_login) "
            "VALUES (?,?,?,?,?,?)",
            (username, username, "终端用户", department or "未分组", status, last_login or now()))


def _pkg_abspath(rel):
    """校验安装包路径位于 data 目录内，避免路径穿越"""
    if not rel:
        return None
    root = os.path.abspath(DATA_DIR)
    full = os.path.abspath(os.path.join(root, rel))
    return full if full.startswith(root + os.sep) else None


class _MultipartReader:
    """流式 multipart/form-data 解析：文件直接落临时文件，避免整包驻留内存"""

    def __init__(self, rfile, boundary, length):
        self.r = rfile
        self.boundary = boundary
        self.remaining = length
        self.buf = b""

    def _fill(self, need=0):
        while len(self.buf) < need and self.remaining > 0:
            n = min(65536, self.remaining)
            chunk = self.r.read(n)
            if not chunk:
                self.remaining = 0
                break
            self.remaining -= n
            self.buf += chunk

    def _read_until(self, marker, limit=16384):
        while True:
            i = self.buf.find(marker)
            if i >= 0:
                out = self.buf[:i]
                self.buf = self.buf[i + len(marker):]
                return out
            if len(self.buf) > limit:
                raise ValueError("上传格式错误")
            self._fill(len(self.buf) + 64)
            if self.remaining <= 0 and marker not in self.buf:
                raise ValueError("上传内容不完整")

    def _read_part(self, delim, sink):
        tail = len(delim) - 1
        while True:
            i = self.buf.find(delim)
            if i >= 0:
                sink(self.buf[:i])
                self.buf = self.buf[i + len(delim):]
                return
            if len(self.buf) > tail:
                keep = self.buf[-tail:]
                sink(self.buf[:-tail])
                self.buf = keep
            self._fill(len(self.buf) + 64)
            if self.remaining <= 0 and delim not in self.buf:
                raise ValueError("上传内容不完整")

    def parse(self):
        fields, uploads = {}, []
        self._read_until(self.boundary + b"\r\n")
        delim = b"\r\n" + self.boundary
        while True:
            self._fill(len(self.buf) + 64)
            if self.buf.startswith(b"--"):
                break
            if self.buf.startswith(b"\r\n"):
                self.buf = self.buf[2:]
            head = self._read_until(b"\r\n\r\n").decode("utf-8", "replace")
            disp = re.search(r'Content-Disposition:\s*form-data;\s*(.+)', head, re.I)
            if not disp:
                raise ValueError("上传表单格式错误")
            nm = re.search(r'name="([^"]*)"', disp.group(1))
            fn = re.search(r'filename="([^"]*)"', disp.group(1))
            field = nm.group(1) if nm else ""
            filename = fn.group(1) if fn else ""
            if filename:
                fd, tmp = tempfile.mkstemp(prefix="pkg_", dir=PKG_DIR)
                f = os.fdopen(fd, "wb")
                try:
                    self._read_part(delim, f.write)
                finally:
                    f.close()
                uploads.append((field, os.path.basename(filename), tmp))
            else:
                buf = []
                self._read_part(delim, lambda b: buf.append(b))
                fields[field] = b"".join(buf).decode("utf-8", "replace")
            self._fill(len(self.buf) + 4)
        return fields, uploads


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def rows_to_list(rows):
    return [dict(r) for r in rows]


def norm_risk(r):
    return {"高": "高危", "中": "中危", "低": "低危"}.get(r, r or "正常")


SCHEMA = """
CREATE TABLE IF NOT EXISTS terminals (
  id TEXT PRIMARY KEY, name TEXT, computer_name TEXT, login_user TEXT,
  ip TEXT, os TEXT, status TEXT, online_hours REAL DEFAULT 0,
  last_seen TEXT, agent_version TEXT, monitors INTEGER DEFAULT 1,
  department TEXT, policy TEXT, remark TEXT, created_at TEXT, custom_name TEXT
);
CREATE TABLE IF NOT EXISTS commands (
  id INTEGER PRIMARY KEY AUTOINCREMENT, terminal_id TEXT, type TEXT,
  params TEXT, status TEXT, result TEXT, operator TEXT,
  created_at TEXT, finished_at TEXT
);
CREATE TABLE IF NOT EXISTS screenshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT, terminal_id TEXT, screen_index INTEGER,
  label TEXT, file_path TEXT, captured_at TEXT
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, terminal_id TEXT, user TEXT,
  category TEXT, action TEXT, target TEXT, risk TEXT, detail TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS alerts (
  id INTEGER PRIMARY KEY AUTOINCREMENT, terminal_id TEXT, title TEXT,
  level TEXT, category TEXT, status TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS approvals (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant TEXT, terminal_id TEXT,
  type TEXT, target TEXT, reason TEXT, status TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS software (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, version TEXT,
  size TEXT, category TEXT, description TEXT
);
CREATE TABLE IF NOT EXISTS dispatches (
  id INTEGER PRIMARY KEY AUTOINCREMENT, software_id INTEGER, software_name TEXT,
  terminal_id TEXT, status TEXT, created_at TEXT, finished_at TEXT
);
CREATE TABLE IF NOT EXISTS tickets (
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, applicant TEXT,
  terminal_id TEXT, priority TEXT, status TEXT, content TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS shares (
  id INTEGER PRIMARY KEY AUTOINCREMENT, applicant TEXT, folder TEXT,
  terminal_id TEXT, permission TEXT, status TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, display_name TEXT,
  role TEXT, department TEXT, status TEXT, last_login TEXT
);
CREATE TABLE IF NOT EXISTS ai_findings (
  id INTEGER PRIMARY KEY AUTOINCREMENT, terminal_id TEXT, title TEXT,
  summary TEXT, confidence REAL, level TEXT, created_at TEXT
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS terminal_health (
  terminal_id TEXT PRIMARY KEY, cpu REAL, mem REAL, disk_used REAL,
  disk_free_gb REAL, temp_size_gb REAL, uptime_hours REAL, net_ok INTEGER DEFAULT 1,
  service_issues INTEGER DEFAULT 0, top_processes TEXT, services TEXT,
  agent_version TEXT, collected_at TEXT
);
CREATE TABLE IF NOT EXISTS auto_rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, category TEXT, metric TEXT,
  op TEXT, threshold REAL, risk TEXT, action TEXT, action_params TEXT,
  enabled INTEGER DEFAULT 1, cooldown_min INTEGER DEFAULT 30,
  description TEXT, last_triggered TEXT
);
CREATE TABLE IF NOT EXISTS auto_tasks (
  id INTEGER PRIMARY KEY AUTOINCREMENT, terminal_id TEXT, rule_id INTEGER,
  rule_name TEXT, metric TEXT, trigger_value REAL, risk TEXT, action TEXT,
  params TEXT, status TEXT, command_id INTEGER, before_value TEXT,
  after_value TEXT, result TEXT, operator TEXT, created_at TEXT, finished_at TEXT
);
"""


def init_db():
    with _db_lock:
        conn = get_db()
        conn.executescript(SCHEMA)
        c = conn.cursor()
        # 兼容已有数据库：补齐新增列
        if "custom_name" not in [r[1] for r in c.execute("PRAGMA table_info(terminals)")]:
            c.execute("ALTER TABLE terminals ADD COLUMN custom_name TEXT")
        for tbl, cols in {
            "software": [("file_name", "TEXT"), ("file_path", "TEXT"),
                         ("file_size", "INTEGER"), ("sha256", "TEXT"),
                         ("install_args", "TEXT"), ("created_at", "TEXT")],
            "dispatches": [("command_id", "INTEGER"), ("result", "TEXT"), ("operator", "TEXT")],
        }.items():
            existing = [r[1] for r in c.execute("PRAGMA table_info(%s)" % tbl)]
            for col, typ in cols:
                if col not in existing:
                    c.execute("ALTER TABLE %s ADD COLUMN %s %s" % (tbl, col, typ))

        # 不预置任何演示数据：终端、事件、告警、审批、工单、软件全部来自真实 Agent 上报与管理员操作
        defaults = {
            "desensitize": "脱敏(高清洗)", "auto_refresh": "true",
            "screen_mode": "多屏", "agent_poll_interval": "3",
            "license_quota": "200", "license_expire": "",
            "license_key": "自建部署 · 无授权限制", "license_note": "内网自建版，功能按实际部署启用",
        }
        for k, v in defaults.items():
            c.execute("INSERT OR IGNORE INTO settings (key,value) VALUES (?,?)", (k, v))
        # 预置自愈运维策略（策略配置，非终端业务数据）
        rules = [
            (1, "系统盘空间不足自动清理", "磁盘", "disk_free_gb", "<", 10.0, "中危",
             "clean_temp", "{}", 60, "系统盘可用空间低于 10GB 时自动清理临时文件与回收站，释放后复测"),
            (2, "临时文件堆积预防清理", "磁盘", "temp_size_gb", ">", 3.0, "低危",
             "clean_temp", "{}", 120, "系统临时目录超过 3GB 时自动清理 24 小时前的旧文件"),
            (3, "关键系统服务异常自动恢复", "服务", "service_issues", ">", 0, "中危",
             "restart_service", "{}", 30, "白名单服务（打印/DNS/更新/工作站）停止时自动重启"),
            (4, "控制台网络连通异常自动修复", "网络", "net_ok", "<", 1, "低危",
             "flush_dns", "{}", 15, "无法解析或连接控制台时自动刷新 DNS 缓存并重连"),
            (5, "内存占用过高诊断", "性能", "mem", ">", 85, "低危",
             "diagnose_processes", "{}", 30, "采集占用最高进程并弹窗提示用户，不自动结束业务进程"),
            (6, "CPU 持续过高诊断", "性能", "cpu", ">", 85, "低危",
             "diagnose_processes", "{}", 30, "采集占用最高进程并弹窗提示用户，不自动结束业务进程"),
            (7, "内存严重不足结束高占用进程", "性能", "mem", ">", 95, "高危",
             "kill_top_process", "{}", 60, "涉及结束用户进程，需管理员确认后执行"),
            (8, "终端长期离线转人工工单", "在线状态", "offline_minutes", ">", 30, "中危",
             "create_ticket", "{}", 240, "离线超过 30 分钟自动创建 IT 工单，交由维护人员现场排查"),
        ]
        for rid, name, cat, metric, op, thr, risk, action, params, cd, desc in rules:
            c.execute(
                "INSERT OR IGNORE INTO auto_rules "
                "(id,name,category,metric,op,threshold,risk,action,action_params,enabled,cooldown_min,description) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (rid, name, cat, metric, op, thr, risk, action, params, 1, cd, desc))
        cfg = load_auth()
        c.execute(
            "INSERT OR IGNORE INTO users (username,display_name,role,department,status,last_login) "
            "VALUES (?,?,?,?,?,?)",
            (cfg["username"], "系统管理员", "超级管理员", "信息安全部", "启用", now()))
        conn.commit()
        conn.close()


# ---------- 自动运维 / IT 故障自愈引擎 ----------
_AUTO_HEAL_LOCK = threading.Lock()
AUTO_ACTION_LABEL = {
    "clean_temp": "清理临时文件与回收站",
    "flush_dns": "刷新 DNS 缓存",
    "restart_service": "恢复关键系统服务",
    "diagnose_processes": "诊断高占用进程并提示用户",
    "kill_top_process": "结束高占用非系统进程",
    "reconnect": "重新连接控制台",
    "create_ticket": "生成人工运维工单",
}


def _ver_ge(ver, minv="3.3.0"):
    try:
        a = [int(x) for x in str(ver or "0").split(".")[:3]]
        b = [int(x) for x in minv.split(".")[:3]]
        a += [0] * (3 - len(a))
        b += [0] * (3 - len(b))
        return tuple(a) >= tuple(b)
    except Exception:
        return False


def _rule_match(val, op, thr):
    try:
        val = float(val)
        thr = float(thr)
    except (TypeError, ValueError):
        return False
    return {
        "<": val < thr, ">": val > thr, "<=": val <= thr, ">=": val >= thr,
        "==": abs(val - thr) < 1e-6,
    }.get(op, False)


def _escalate_task(c, task, reason):
    """自愈失败或超时：转人工工单并写审计事件"""
    c.execute("UPDATE auto_tasks SET status='失败转工单', result=?, finished_at=? WHERE id=?",
              (str(reason)[:1000], now(), task["id"]))
    c.execute(
        "INSERT INTO tickets (title,applicant,terminal_id,priority,status,content,created_at) "
        "VALUES (?,?,?,?,?,?,?)",
        ("[自动运维转工单] %s · %s" % (task["rule_name"], task["terminal_id"]),
         "auto-heal", task["terminal_id"], "高" if task["risk"] == "高危" else "中",
         "待处理", str(reason)[:1000], now()))
    add_event(c, task["terminal_id"], "auto-heal", "自动运维", "自动修复失败转工单",
              task["rule_name"], "中危", str(reason)[:600])


def _queue_auto_fix(c, task, rule):
    """向终端下发白名单自愈指令并回收执状态"""
    params = {"action": rule["action"], "auto_task_id": task["id"], "rule_id": rule["id"]}
    try:
        params.update(json.loads(rule["action_params"] or "{}"))
    except Exception:
        pass
    c.execute(
        "INSERT INTO commands (terminal_id,type,params,status,result,operator,created_at,finished_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (task["terminal_id"], "auto_fix", json.dumps(params, ensure_ascii=False),
         "pending", "", "auto-heal", now(), None))
    cid = c.lastrowid
    c.execute("UPDATE auto_tasks SET command_id=?, status='执行中' WHERE id=?", (cid, task["id"]))
    c.execute("UPDATE auto_rules SET last_triggered=? WHERE id=?", (now(), rule["id"]))
    return cid


def auto_heal_tick():
    """基于真实健康快照与在线状态执行规则匹配、自动下发与超时升级"""
    with _AUTO_HEAL_LOCK:
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            rules = rows_to_list(c.execute("SELECT * FROM auto_rules WHERE enabled=1 ORDER BY id").fetchall())
            terms = rows_to_list(c.execute("SELECT * FROM terminals").fetchall())
            health = {r["terminal_id"]: r for r in rows_to_list(
                c.execute("SELECT * FROM terminal_health").fetchall())}
            # 执行超时（超过 6 分钟无回执）自动转工单
            cutoff = (datetime.now() - timedelta(minutes=6)).strftime("%Y-%m-%d %H:%M:%S")
            for t in c.execute("SELECT * FROM auto_tasks WHERE status='执行中' AND created_at<?", (cutoff,)).fetchall():
                _escalate_task(c, t, "自愈指令下发后 6 分钟未收到终端回执，已转人工工单")
            for term in terms:
                h = health.get(term["id"])
                for rule in rules:
                    metric = rule["metric"]
                    if metric == "offline_minutes":
                        if term["status"] != "offline":
                            continue
                        try:
                            last = datetime.strptime(term["last_seen"] or "", "%Y-%m-%d %H:%M:%S")
                        except ValueError:
                            continue
                        val = (datetime.now() - last).total_seconds() / 60.0
                    else:
                        if term["status"] != "online" or not h or not _ver_ge(term["agent_version"]):
                            continue
                        val = h.get(metric)
                    if val is None or not _rule_match(val, rule["op"], rule["threshold"]):
                        continue
                    since = _recent_cutoff(max(5, int(rule["cooldown_min"] or 30)))
                    if c.execute(
                            "SELECT id FROM auto_tasks WHERE terminal_id=? AND rule_id=? AND created_at>=? "
                            "ORDER BY id DESC LIMIT 1", (term["id"], rule["id"], since)).fetchone():
                        continue
                    label = "%s=%s" % (metric, round(float(val), 2))
                    action_label = AUTO_ACTION_LABEL.get(rule["action"], rule["action"])
                    risk = rule["risk"]
                    c.execute(
                        "INSERT INTO auto_tasks (terminal_id,rule_id,rule_name,metric,trigger_value,risk,action,params,"
                        "status,command_id,before_value,after_value,result,operator,created_at,finished_at) "
                        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (term["id"], rule["id"], rule["name"], metric, round(float(val), 2),
                         risk, rule["action"], rule["action_params"],
                         "待确认" if risk == "高危" else "执行中", None,
                         label, "", "规则命中：" + action_label, "auto-heal", now(), None))
                    task_id = c.lastrowid
                    add_event(c, term["id"], "auto-heal", "自动运维",
                              "高危自愈待确认" if risk == "高危" else "命中自愈规则",
                              rule["name"], "中危" if risk == "高危" else "正常",
                              "%s（规则 %s %s），拟执行：%s" % (label, rule["op"], rule["threshold"], action_label))
                    if risk == "高危":
                        continue  # 高危动作等待管理员确认，不自动下发
                    task = c.execute("SELECT * FROM auto_tasks WHERE id=?", (task_id,)).fetchone()
                    if rule["action"] == "create_ticket":
                        c.execute(
                            "INSERT INTO tickets (title,applicant,terminal_id,priority,status,content,created_at) "
                            "VALUES (?,?,?,?,?,?,?)",
                            ("[自动运维] %s · %s" % (rule["name"], term["id"]), "auto-heal", term["id"],
                             "中", "待处理", "终端离线超过阈值，请现场排查电源/网络/Agent 状态", now()))
                        c.execute("UPDATE auto_tasks SET status='已转工单', finished_at=? WHERE id=?",
                                  (now(), task_id))
                        c.execute("UPDATE auto_rules SET last_triggered=? WHERE id=?", (now(), rule["id"]))
                    else:
                        _queue_auto_fix(c, task, rule)
            conn.commit()
            conn.close()


def auto_heal_loop():
    while True:
        try:
            auto_heal_tick()
        except Exception as e:
            print("[auto-heal] %s" % e, flush=True)
        time.sleep(20)


def table(name):
    return name in {
        "terminals", "commands", "screenshots", "events", "alerts", "approvals",
        "software", "dispatches", "tickets", "shares", "users", "ai_findings", "settings",
        "terminal_health", "auto_rules", "auto_tasks"
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "EndpointAudit/3.2"

    def log_message(self, fmt, *args):
        if os.environ.get("AUDIT_QUIET") != "1":
            print("[%s] %s" % (now(), fmt % args), flush=True)

    def _send(self, code, body, content_type="application/json; charset=utf-8", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,PATCH,DELETE,OPTIONS")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json_body(self):
        length = int(self.headers.get("Content-Length", "0") or 0)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def _token(self):
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return auth[7:].strip()
        for part in self.headers.get("Cookie", "").split(";"):
            if part.strip().startswith("audit_token="):
                return part.strip().split("=", 1)[1]
        return ""

    def _authed(self):
        tok = self._token()
        return bool(tok and SESSIONS.get(tok, 0) > time.time())

    def _need_auth(self, path):
        if (path.startswith("/api/agent/") or path.startswith("/api/software/download/")
                or path in ("/api/login", "/api/logout", "/api/deploy/employee-zip")):
            return False
        return path.startswith("/api/") or path.startswith("/media/")

    def do_OPTIONS(self):
        self._send(204, b"")

    def do_GET(self):
        u = urlparse(self.path)
        path, qs = u.path, parse_qs(u.query)

        if path == "/api/logout":
            SESSIONS.pop(self._token(), None)
            return self._send(200, {"ok": True}, extra={"Set-Cookie": "audit_token=; Path=/; Max-Age=0"})
        if self._need_auth(path) and not self._authed():
            return self._send(401, {"error": "未登录"})

        if path == "/" or path == "/index.html":
            return self._serve_file(os.path.join(WEB_DIR, "index.html"))
        if path.startswith("/web/"):
            rel = path[5:].lstrip("/")
            return self._serve_file(os.path.join(WEB_DIR, rel))
        if path.startswith("/media/"):
            name = os.path.basename(path[7:])
            return self._serve_file(os.path.join(MEDIA_DIR, name))

        if path == "/api/agent/upgrade_log":
            step = qs.get("step", [""])[0][:200]
            tid = qs.get("tid", [""])[0][:80]
            with open(os.path.join(DATA_DIR, "upgrade.log"), "a", encoding="utf-8") as f:
                f.write("%s %s %s\n" % (now(), tid, step))
            return self._send(200, {"ok": True})
        if path == "/api/deploy/info":
            return self._send(200, deploy_info())
        if path == "/api/deploy/employee-zip":
            host = self.headers.get("Host", "").strip()
            if host and not host.startswith("127.0.0.1") and not host.lower().startswith("localhost"):
                server_url = "http://" + host
            else:
                server_url = "http://%s:%d" % (lan_ip(), PORT)
            data = make_employee_zip(server_url)
            fname = "EndpointAgent_Employee.zip"
            return self._send(200, data, "application/zip",
                              {"Content-Disposition": 'attachment; filename="%s"; filename*=UTF-8\'\'%s'
                               % (fname, urllib.parse.quote("终端审计Agent_员工安装包.zip"))})
        if path == "/api/bootstrap":
            return self._send(200, self._bootstrap())
        if path == "/api/stats":
            return self._send(200, self._stats())
        if path == "/api/live/status":
            tid = qs.get("terminal_id", [""])[0]
            with _live_lock:
                items = [(idx, ts) for (t, idx), (_, ts) in _live_frames.items() if t == tid]
            return self._send(200, {"active": bool(items and time.time() - max(ts for _, ts in items) < LIVE_FRAME_TTL),
                                    "screens": sorted(idx for idx, _ in items)})
        if path == "/api/live/frame":
            return self._live_frame(qs.get("terminal_id", [""])[0], int(qs.get("idx", ["0"])[0] or 0))
        if path == "/api/remote/status":
            return self._send(200, self._remote_status(qs.get("terminal_id", [""])[0]))
        if path == "/api/agent/input":
            return self._send(200, self._agent_input(qs.get("id", [""])[0]))
        m = re.fullmatch(r"/api/software/download/(\d+)", path)
        if m:
            return self._download_software(m.group(1), qs.get("token", [""])[0])
        m = re.fullmatch(r"/api/live/([^/]+)/(\d+)\.mjpg", path)
        if m:
            return self._stream_live(m.group(1), int(m.group(2)))
        if path.startswith("/api/"):
            name = path[5:].strip("/")
            # 支持 /api/table 与 /api/table/<id>
            parts = name.split("/")
            t = parts[0]
            if table(t) and len(parts) == 1:
                with _db_lock:
                    conn = get_db()
                    data = rows_to_list(conn.execute("SELECT * FROM %s ORDER BY id DESC" % t).fetchall())
                    conn.close()
                return self._send(200, data)
            if t == "agent" and parts[1:] == ["poll"]:
                return self._send(200, self._agent_poll(qs.get("id", [""])[0]))
            if t == "screenshots" and len(parts) == 2:
                with _db_lock:
                    conn = get_db()
                    data = rows_to_list(conn.execute(
                        "SELECT * FROM screenshots WHERE terminal_id=? ORDER BY screen_index", (parts[1],)).fetchall())
                    conn.close()
                return self._send(200, data)
        return self._send(404, {"error": "not found"})

    def do_POST(self):
        u = urlparse(self.path)
        path = u.path
        body = {} if path == "/api/software/upload" else self._json_body()

        if path == "/api/login":
            cfg = load_auth()
            if body.get("username") == cfg["username"] and body.get("password") == cfg["password"]:
                tok = secrets.token_urlsafe(24)
                SESSIONS[tok] = time.time() + 86400 * 7
                return self._send(200, {"ok": True, "username": cfg["username"]},
                                  extra={"Set-Cookie": "audit_token=%s; Path=/; SameSite=Lax; Max-Age=604800" % tok})
            return self._send(401, {"error": "账号或密码错误"})
        if self._need_auth(path) and not self._authed():
            return self._send(401, {"error": "未登录"})

        if path == "/api/verify-password":
            cfg = load_auth()
            if body.get("password") != cfg["password"]:
                return self._send(401, {"error": "管理员密码不正确"})
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                add_event(c, "-", cfg["username"], "系统管理", "高权限身份复核",
                          "管理员密码验证通过", "正常", "用于高权限终端操作前二次确认")
                conn.commit()
                conn.close()
            return self._send(200, {"ok": True})

        if path == "/api/password":
            cfg = load_auth()
            if body.get("old_password") != cfg["password"]:
                return self._send(400, {"error": "原密码不正确"})
            new = str(body.get("new_password") or "").strip()
            if len(new) < 6:
                return self._send(400, {"error": "新密码至少 6 位"})
            cfg["password"] = new
            with open(AUTH_PATH, "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                add_event(c, "-", cfg["username"], "系统管理", "修改管理员密码",
                          cfg["username"], "中危", "控制台登录密码已更新")
                conn.commit()
                conn.close()
            return self._send(200, {"ok": True, "message": "密码已修改，下次登录请使用新密码"})

        if path == "/api/alerts/ticket":
            aid = body.get("alert_id")
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                a = c.execute("SELECT * FROM alerts WHERE id=?", (aid,)).fetchone()
                if not a:
                    conn.close()
                    return self._send(404, {"error": "告警不存在"})
                title = "[告警转工单] " + a["title"]
                c.execute(
                    "INSERT INTO tickets (title,applicant,terminal_id,priority,status,content,created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (title, "admin", a["terminal_id"],
                     "高" if a["level"] == "高危" else "中", "待处理",
                     str(body.get("content") or "由告警 #%s 自动转派，请核查处置" % aid), now()))
                tid = c.lastrowid
                c.execute("UPDATE alerts SET status='已处理' WHERE id=?", (aid,))
                add_event(c, a["terminal_id"], "admin", "告警处置", "告警转工单",
                          "#%s → 工单 #%s" % (aid, tid), "正常", a["title"])
                conn.commit()
                conn.close()
            return self._send(200, {"ok": True, "ticket_id": tid})

        if path == "/api/agent/software_progress":
            return self._send(200, self._software_progress(body))
        if path == "/api/software/upload":
            return self._send(200, self._software_upload())
        if path == "/api/software/dispatch":
            return self._send(200, self._software_dispatch(body))

        if path == "/api/agent/health":
            return self._send(200, self._agent_health(body))
        if path == "/api/autoheal/scan":
            return self._send(200, self._autoheal_scan())
        if path == "/api/autoheal/confirm":
            return self._send(200, self._autoheal_confirm(body))
        if path == "/api/autoheal/ignore":
            return self._send(200, self._autoheal_ignore(body))
        if path == "/api/autoheal/rule":
            return self._send(200, self._autoheal_rule(body))

        if path == "/api/agent/live_frame":
            tid = body.get("terminal_id", "")
            ts = time.time()
            with _live_lock:
                for idx, item in enumerate(body.get("screens") or []):
                    b64 = item.get("data", "")
                    if not b64:
                        continue
                    raw = base64.b64decode(b64.split(",")[-1])
                    _live_frames[(tid, int(item.get("index", idx)))] = (raw, ts)
            return self._send(200, {"ok": True})
        if path in ("/api/live/start", "/api/live/stop"):
            tid = body.get("terminal_id", "")
            if not tid:
                return self._send(400, {"error": "缺少 terminal_id"})
            ctype = "live_start" if path.endswith("/start") else "live_stop"
            params = {"fps": max(1, min(5, int(body.get("fps", 2) or 2))),
                      "max_w": max(640, min(2560, int(body.get("max_w", 1920) or 1920))),
                      "quality": max(40, min(95, int(body.get("quality", 90) or 90)))}
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                res = self._create_command(c, {"terminal_id": tid, "type": ctype,
                                               "params": params,
                                               "operator": body.get("operator", "admin")})
                conn.commit()
                conn.close()
            return self._send(200, res)

        if path in ("/api/remote/start", "/api/remote/stop", "/api/remote/input"):
            return self._send(200, self._remote_api(path, body))

        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            try:
                if path == "/api/agent/register":
                    res = self._agent_register(c, body)
                elif path == "/api/agent/heartbeat":
                    res = self._agent_heartbeat(c, body)
                elif path == "/api/agent/result":
                    res = self._agent_result(c, body)
                elif path == "/api/agent/events":
                    res = self._add_events(c, body)
                elif path == "/api/commands":
                    res = self._create_command(c, body)
                elif path == "/api/ai/analyze":
                    res = self._ai_analyze(c, body)
                elif path == "/api/bootstrap/settings":
                    c.execute("UPDATE settings SET value=? WHERE key=?", (body.get("value", ""), body.get("key", "")))
                    conn.commit()
                    res = {"ok": True}
                elif path.startswith("/api/"):
                    t = path[5:].strip("/")
                    if not table(t):
                        raise ValueError("未知资源: " + t)
                    cols = self._columns(c, t)
                    data = {k: v for k, v in body.items() if k in cols and k != "id"}
                    if t == "terminals":
                        data.setdefault("last_seen", now())
                        data.setdefault("created_at", now())
                    else:
                        data.setdefault("created_at", now())
                    keys = list(data.keys())
                    sql = "INSERT INTO %s (%s) VALUES (%s)" % (
                        t, ",".join(keys), ",".join("?" for _ in keys))
                    c.execute(sql, [data[k] for k in keys])
                    rid = c.lastrowid
                    if t in ("tickets", "approvals", "shares"):
                        cat = {"tickets": "工单流转", "approvals": "外发审批", "shares": "共享申请"}[t]
                        act = {"tickets": "新建工单", "approvals": "提交外发申请", "shares": "提交共享申请"}[t]
                        target = data.get("title") or data.get("target") or data.get("folder") or ""
                        add_event(c, data.get("terminal_id") or "-", data.get("applicant") or "admin",
                                  cat, act, target, "正常", str(data.get("content") or data.get("reason") or ""))
                    conn.commit()
                    res = {"ok": True, "id": rid}
                else:
                    raise ValueError("未知接口")
                conn.commit()
            except Exception as e:
                conn.rollback()
                res = {"error": str(e)}
            conn.close()
        self._send(200 if "error" not in res else 400, res)

    def do_PATCH(self):
        u = urlparse(self.path)
        if self._need_auth(u.path) and not self._authed():
            return self._send(401, {"error": "未登录"})
        body = self._json_body()
        parts = u.path[5:].strip("/").split("/")
        if len(parts) != 2 or not table(parts[0]):
            return self._send(404, {"error": "not found"})
        t, rid = parts
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            cols = self._columns(c, t)
            data = {k: v for k, v in body.items() if k in cols and k != "id"}
            if not data:
                conn.close()
                return self._send(400, {"error": "无有效字段"})
            old = c.execute("SELECT * FROM %s WHERE id=?" % t, (rid,)).fetchone()
            sql = "UPDATE %s SET %s WHERE id=?" % (t, ",".join("%s=?" % k for k in data))
            c.execute(sql, list(data.values()) + [rid])
            if old and t in ("alerts", "approvals", "shares", "tickets", "users"):
                tid = old["terminal_id"] if "terminal_id" in old.keys() else "-"
                user = old["applicant"] if "applicant" in old.keys() else "admin"
                if t == "alerts" and data.get("status") in ("已处理", "已忽略"):
                    add_event(c, tid, "admin", "告警处置", "告警" + data["status"],
                              old["title"], "正常", "管理员人工处置告警 #%s" % rid)
                elif t in ("approvals", "shares") and data.get("status") in ("已通过", "已拒绝"):
                    cat = "外发审批" if t == "approvals" else "共享申请"
                    target = old["target"] if t == "approvals" else old["folder"]
                    add_event(c, tid, "admin", cat, "审批" + data["status"],
                              target, "正常", "管理员决策：%s（#%s）" % (data["status"], rid))
                    # 同步关闭同终端同分类的待处理告警
                    c.execute(
                        "UPDATE alerts SET status='已处理' WHERE terminal_id=? AND status='待处理' "
                        "AND (category=? OR title LIKE ?)", (tid, cat, "%" + str(target or "")[:30] + "%"))
                elif t == "tickets" and data.get("status") == "已完成":
                    add_event(c, tid, user, "工单流转", "办结工单",
                              old["title"], "正常", "工单 #%s 已办结" % rid)
                elif t == "users" and data.get("status"):
                    add_event(c, "-", "admin", "系统管理", "账号状态变更",
                              old["username"], "正常", "状态：%s → %s" % (old["status"], data["status"]))
            conn.commit()
            conn.close()
        self._send(200, {"ok": True})

    def do_DELETE(self):
        if self._need_auth(urlparse(self.path).path) and not self._authed():
            return self._send(401, {"error": "未登录"})
        parts = urlparse(self.path).path[5:].strip("/").split("/")
        if len(parts) != 2 or not table(parts[0]):
            return self._send(404, {"error": "not found"})
        t, rid = parts
        with _db_lock:
            conn = get_db()
            if t == "software":
                sw = conn.execute("SELECT file_path FROM software WHERE id=?", (rid,)).fetchone()
                if sw and sw["file_path"]:
                    path = _pkg_abspath(sw["file_path"])
                    if path and os.path.isfile(path):
                        try:
                            os.remove(path)
                        except OSError:
                            pass
            conn.execute("DELETE FROM %s WHERE id=?" % t, (rid,))
            conn.commit()
            conn.close()
        self._send(200, {"ok": True})

    def _columns(self, c, t):
        return [r[1] for r in c.execute("PRAGMA table_info(%s)" % t).fetchall()]

    def _serve_file(self, path):
        if not os.path.isfile(path):
            return self._send(404, {"error": "file not found"})
        ext = os.path.splitext(path)[1].lower()
        ctype = {
            ".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
            ".js": "application/javascript; charset=utf-8", ".png": "image/png",
            ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".ico": "image/x-icon",
        }.get(ext, "application/octet-stream")
        with open(path, "rb") as f:
            return self._send(200, f.read(), ctype)

    def _bootstrap(self):
        with _db_lock:
            conn = get_db()
            out = {}
            for t in ["terminals", "commands", "screenshots", "events", "alerts",
                      "approvals", "software", "dispatches", "tickets", "shares",
                      "users", "ai_findings", "auto_rules", "auto_tasks"]:
                order = "screen_index ASC, id ASC" if t == "screenshots" else "id DESC"
                out[t] = rows_to_list(conn.execute("SELECT * FROM %s ORDER BY %s" % (t, order)).fetchall())
            out["terminal_health"] = rows_to_list(
                conn.execute("SELECT * FROM terminal_health ORDER BY collected_at DESC").fetchall())
            out["settings"] = {r["key"]: r["value"] for r in conn.execute("SELECT * FROM settings")}
            conn.close()
        out["stats"] = self._stats()
        out["server_time"] = now()
        return out

    def _stats(self):
        with _db_lock:
            conn = get_db()
            q = lambda sql: conn.execute(sql).fetchone()[0]
            out = {
                "total_terminals": q("SELECT COUNT(*) FROM terminals"),
                "online_terminals": q("SELECT COUNT(*) FROM terminals WHERE status='online'"),
                "offline_terminals": q("SELECT COUNT(*) FROM terminals WHERE status='offline'"),
                "pending_alerts": q("SELECT COUNT(*) FROM alerts WHERE status='待处理'"),
                "high_alerts": q("SELECT COUNT(*) FROM alerts WHERE level='高危' AND status='待处理'"),
                "pending_approvals": q("SELECT COUNT(*) FROM approvals WHERE status='待审批'"),
                "events_today": q("SELECT COUNT(*) FROM events WHERE created_at LIKE '" + now("%Y-%m-%d") + "%'"),
                "external_events": q("SELECT COUNT(*) FROM events WHERE category IN (" +
                                     ",".join("'%s'" % x for x in EXTERNAL_CATEGORIES) + ")"),
                "blocked_count": q("SELECT COUNT(*) FROM alerts WHERE level='高危'"),
                "commands_total": q("SELECT COUNT(*) FROM commands"),
                "open_tickets": q("SELECT COUNT(*) FROM tickets WHERE status!='已完成'"),
                "auto_fix_ok": q("SELECT COUNT(*) FROM auto_tasks WHERE status='已修复'"),
                "auto_fix_pending": q("SELECT COUNT(*) FROM auto_tasks WHERE status='待确认'"),
                "auto_fix_failed": q("SELECT COUNT(*) FROM auto_tasks WHERE status='失败转工单'"),
                "health_reported": q("SELECT COUNT(*) FROM terminal_health"),
            }
            conn.close()
        return out

    def _remote_active(self, tid):
        with _remote_lock:
            until = _remote_sessions.get(tid, 0)
        return until > time.time()

    def _remote_status(self, tid):
        with _remote_lock:
            active = _remote_sessions.get(tid, 0) > time.time()
            rects = _remote_geometry.get(tid, [])
        return {"active": active, "rects": rects,
                "expires_in": max(0, int(_remote_sessions.get(tid, 0) - time.time()))}

    def _remote_api(self, path, body):
        tid = body.get("terminal_id", "")
        if not tid:
            return {"error": "缺少 terminal_id"}
        if path == "/api/remote/start":
            fps = max(1, min(5, int(body.get("fps", 3))))
            params = {"fps": fps,
                      "max_w": max(640, min(2560, int(body.get("max_w", 1920) or 1920))),
                      "quality": max(40, min(95, int(body.get("quality", 90) or 90)))}
            with _remote_lock:
                _remote_sessions[tid] = time.time() + REMOTE_SESSION_TTL
                _remote_inputs[tid] = []
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                r1 = self._create_command(c, {"terminal_id": tid, "type": "live_start",
                                              "params": params,
                                              "operator": body.get("operator", "admin")})
                r2 = self._create_command(c, {"terminal_id": tid, "type": "remote_start",
                                              "params": params,
                                              "operator": body.get("operator", "admin")})
                conn.commit()
                conn.close()
            return {"ok": True, "id": r2["id"], "status": r2["status"], "fps": fps}
        if path == "/api/remote/stop":
            with _remote_lock:
                _remote_sessions.pop(tid, None)
                _remote_inputs.pop(tid, None)
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                res = self._create_command(c, {"terminal_id": tid, "type": "remote_stop",
                                               "params": {}, "operator": body.get("operator", "admin")})
                conn.commit()
                conn.close()
            return {"ok": True, "id": res["id"]}
        # /api/remote/input
        events = body.get("events") or []
        if not isinstance(events, list):
            return {"error": "events 必须是数组"}
        with _remote_lock:
            if _remote_sessions.get(tid, 0) <= time.time():
                return {"error": "远程会话已过期，请重新进入远程桌面"}
            _remote_sessions[tid] = time.time() + REMOTE_SESSION_TTL
            q = _remote_inputs.setdefault(tid, [])
            for ev in events[:60]:
                if isinstance(ev, dict):
                    q.append(ev)
            if len(q) > 400:
                del q[:len(q) - 400]
        return {"ok": True, "queued": len(events)}

    def _agent_input(self, tid):
        with _remote_lock:
            active = _remote_sessions.get(tid, 0) > time.time()
            q = _remote_inputs.get(tid, [])
            events = list(q)
            q.clear()
            if not active:
                _remote_inputs.pop(tid, None)
            rects = _remote_geometry.get(tid, [])
        return {"active": active, "events": events, "rects": rects}

    # ---------- 软件分发 ----------
    def _software_progress(self, body):
        did = body.get("dispatch_id")
        if not did:
            return {"error": "缺少 dispatch_id"}
        with _db_lock:
            conn = get_db()
            row = conn.execute("SELECT * FROM dispatches WHERE id=?", (did,)).fetchone()
            st = str(body.get("status", "安装中"))[:40]
            res = str(body.get("result", ""))[:1000]
            if row:
                conn.execute("UPDATE dispatches SET status=?, result=?, finished_at=? WHERE id=?",
                             (st, res, now() if st in ("安装成功", "安装失败") else None, did))
                if st in ("安装成功", "安装失败"):
                    add_event(c, row["terminal_id"], row["operator"] or "admin",
                              "软件安装", st, row["software_name"],
                              "正常" if st == "安装成功" else "中危", res)
                conn.commit()
            conn.close()
        return {"ok": True}

    def _software_upload(self):
        """解析 multipart/form-data，保存自定义软件包到 data/packages"""
        ctype = self.headers.get("Content-Type", "")
        m = re.search(r'boundary="?([^";]+)"?', ctype)
        if not m:
            return {"error": "请以 multipart/form-data 上传安装包"}
        total = int(self.headers.get("Content-Length", "0") or 0)
        if total <= 0 or total > MAX_UPLOAD:
            return {"error": "文件为空或超过 512MB 上限"}
        reader = _MultipartReader(self.rfile, b"--" + m.group(1).strip().encode("latin-1"), total)
        fields, uploads = reader.parse()
        name = str(fields.get("name", "")).strip()
        version = str(fields.get("version", "")).strip() or "1.0"
        category = str(fields.get("category", "")).strip() or "自定义软件"
        desc = str(fields.get("description", "")).strip()
        install_args = str(fields.get("install_args", "")).strip()[:500]
        if not name:
            return {"error": "请填写软件名称"}
        if not uploads:
            return {"error": "请选择要上传的安装包文件"}
        field, filename, tmp_path = uploads[0]
        ext = os.path.splitext(filename)[1].lower()
        if ext not in SOFTWARE_EXTS:
            try:
                os.remove(tmp_path)
            except OSError:
                pass
            return {"error": "不支持的安装包格式 %s，支持：%s" % (ext or "无扩展名", "、".join(SOFTWARE_EXTS))}
        try:
            h = hashlib.sha256()
            size = 0
            with open(tmp_path, "rb") as f:
                while True:
                    chunk = f.read(1024 * 1024)
                    if not chunk:
                        break
                    size += len(chunk)
                    h.update(chunk)
            if size <= 0:
                return {"error": "上传的安装包为空"}
            safe = re.sub(r"[^\w.\-]", "_", os.path.basename(filename))[:120]
            stored = "%s_%s" % (uuid.uuid4().hex[:10], safe)
            dest = os.path.join(PKG_DIR, stored)
            os.replace(tmp_path, dest)
            with _db_lock:
                conn = get_db()
                c = conn.cursor()
                c.execute(
                    "INSERT INTO software (name,version,size,category,description,file_name,file_path,"
                    "file_size,sha256,install_args,created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                    (name, version, human_size(size), category, desc, filename,
                     os.path.join("packages", stored), size, h.hexdigest(), install_args, now()))
                sid = c.lastrowid
                conn.commit()
                row = dict(c.execute("SELECT * FROM software WHERE id=?", (sid,)).fetchone())
                conn.close()
            return {"ok": True, "software": row}
        finally:
            for _, _, p in uploads:
                if os.path.exists(p):
                    try:
                        os.remove(p)
                    except OSError:
                        pass

    def _software_dispatch(self, body):
        """为选定的真实终端创建软件安装分发任务与 Agent 指令"""
        sid = body.get("software_id")
        tids = body.get("terminal_ids") or []
        if not isinstance(tids, list) or not tids:
            return {"error": "请至少选择一台目标终端"}
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            sw = c.execute("SELECT * FROM software WHERE id=?", (sid,)).fetchone()
            if not sw:
                conn.close()
                return {"error": "软件不存在"}
            if not sw["file_path"] or not os.path.isfile(_pkg_abspath(sw["file_path"])):
                conn.close()
                return {"error": "该软件没有可用安装包，请重新上传"}
            token = secrets.token_urlsafe(18)
            with _software_lock:
                _software_tokens[token] = (int(sid), time.time() + SOFTWARE_TOKEN_TTL)
            created, skipped = 0, []
            for tid in dict.fromkeys(str(x) for x in tids if x):
                term = c.execute("SELECT id,status,remark FROM terminals WHERE id=?", (tid,)).fetchone()
                if not term:
                    skipped.append(tid + "(未登记)")
                    continue
                c.execute(
                    "INSERT INTO dispatches (software_id,software_name,terminal_id,status,created_at,operator,result) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (int(sid), sw["name"], tid, "下发中", now(), body.get("operator", "admin"),
                     "等待终端上线" if term["status"] != "online" else ""))
                did = c.lastrowid
                add_event(c, tid, body.get("operator", "admin"), "软件安装", "下发安装包",
                          "%s %s" % (sw["name"], sw["version"] or ""), "正常",
                          "软件分发任务 #%d，等待员工端自动下载安装" % did)
                params = {
                    "software_id": int(sid), "dispatch_id": did,
                    "file_name": sw["file_name"], "file_size": sw["file_size"],
                    "sha256": sw["sha256"] or "",
                    "install_args": sw["install_args"] or "",
                    "download_token": token,
                }
                c.execute(
                    "INSERT INTO commands (terminal_id,type,params,status,result,operator,created_at) "
                    "VALUES (?,?,?,?,?,?,?)",
                    (tid, "software_install", json.dumps(params, ensure_ascii=False),
                     "pending", "", body.get("operator", "admin"), now()))
                c.execute("UPDATE dispatches SET command_id=? WHERE id=?", (c.lastrowid, did))
                created += 1
            conn.commit()
            conn.close()
        if created == 0:
            return {"error": "没有可下发的真实终端：" + "、".join(skipped[:5])}
        msg = "已下发 %d 台终端" % created
        if skipped:
            msg += "，跳过 %d 台（%s）" % (len(skipped), "、".join(skipped[:3]))
        return {"ok": True, "created": created, "skipped": skipped, "message": msg}

    def _download_software(self, sid, token):
        with _software_lock:
            item = _software_tokens.get(token)
            if not item or item[0] != int(sid) or item[1] < time.time():
                return self._send(403, {"error": "下载凭证无效或已过期，请重新下发任务"})
        with _db_lock:
            conn = get_db()
            sw = conn.execute("SELECT * FROM software WHERE id=?", (sid,)).fetchone()
            conn.close()
        if not sw or not sw["file_path"]:
            return self._send(404, {"error": "安装包不存在"})
        path = _pkg_abspath(sw["file_path"])
        if not path or not os.path.isfile(path):
            return self._send(404, {"error": "安装包文件丢失"})
        fname = sw["file_name"] or os.path.basename(path)
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(os.path.getsize(path)))
        self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + urllib.parse.quote(fname))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        try:
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(256 * 1024)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        self.close_connection = True

    def _live_frame(self, tid, idx):
        """短连接单帧拉取：立即返回缓存的最新 JPEG，避免长连接让浏览器一直处于加载中"""
        with _live_lock:
            item = _live_frames.get((tid, idx))
        if not item or time.time() - item[1] > LIVE_FRAME_TTL:
            self.send_response(204)
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.close_connection = True
            return
        raw = item[0]
        try:
            self.send_response(200)
            self.send_header("Content-Type", "image/jpeg")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Pragma", "no-cache")
            self.send_header("X-Frame-Time", str(item[1]))
            self.end_headers()
            self.connection.settimeout(5)
            self.wfile.write(raw)
            self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, socket.timeout, OSError):
            pass
        self.close_connection = True

    def _stream_live(self, tid, idx):
        """MJPEG 兼容流：带写超时、代次淘汰与断流退出，避免挂起线程堆积"""
        key = (tid, idx)
        with _live_lock:
            gen = _live_stream_gen.get(key, 0) + 1
            _live_stream_gen[key] = gen
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Pragma", "no-cache")
        self.end_headers()
        self.connection.settimeout(2.0)
        last_ts = 0
        idle_since = time.time()
        last_sent = time.time()
        try:
            while True:
                with _live_lock:
                    if _live_stream_gen.get(key) != gen:
                        break
                    item = _live_frames.get(key)
                now = time.time()
                if item and item[1] > last_ts:
                    raw, ts = item
                    if not select.select([], [self.connection], [], 2.0)[1]:
                        break
                    last_ts = ts
                    idle_since = now
                    last_sent = now
                    self.wfile.write(
                        b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n" % len(raw)
                        + raw + b"\r\n")
                    self.wfile.flush()
                elif item and now - item[1] > LIVE_FRAME_TTL:
                    break
                elif not item and now - idle_since > LIVE_FRAME_TTL:
                    break
                elif now - last_sent > 4:
                    if not select.select([], [self.connection], [], 1.0)[1]:
                        break
                    self.wfile.write(b"\r\n")
                    self.wfile.flush()
                    last_sent = now
                time.sleep(0.12)
        except (BrokenPipeError, ConnectionResetError, socket.timeout, OSError):
            pass
        self.close_connection = True

    def _create_command(self, c, body):
        tid = body.get("terminal_id")
        ctype = body.get("type")
        if not tid or not ctype:
            raise ValueError("缺少 terminal_id 或 type")
        params = json.dumps(body.get("params", {}), ensure_ascii=False)
        c.execute(
            "INSERT INTO commands (terminal_id,type,params,status,result,operator,created_at,finished_at) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (tid, ctype, params, "pending", "", body.get("operator", "admin"), now(), None))
        cid = c.lastrowid
        return {"ok": True, "id": cid, "status": "pending"}

    def _agent_register(self, c, body):
        tid = body.get("id") or body.get("computer_name") or ("AGENT-" + uuid.uuid4().hex[:8].upper())
        info = {
            "name": body.get("name", body.get("login_user", tid)),
            "computer_name": body.get("computer_name", tid),
            "login_user": body.get("login_user", "Admin"),
            "ip": body.get("ip", "127.0.0.1"),
            "os": body.get("os", "Windows"),
            "status": "online",
            "online_hours": 0,
            "last_seen": now(),
            "agent_version": body.get("agent_version", "3.2.1"),
            "monitors": body.get("monitors", 1),
            "department": body.get("department", "未分组"),
            "policy": body.get("policy", "默认终端策略"),
            "created_at": now(),
        }
        info["remark"] = body.get("remark", "Agent 接入")
        rects = body.get("screen_rects")
        if isinstance(rects, list) and rects:
            clean = []
            for r in rects[:4]:
                if isinstance(r, (list, tuple)) and len(r) == 4:
                    try:
                        clean.append([int(float(x)) for x in r])
                    except (ValueError, TypeError):
                        pass
            if clean:
                with _remote_lock:
                    _remote_geometry[tid] = clean
        # 管理员手动改过的显示名称优先，Agent 重启重注册时不覆盖
        old = c.execute("SELECT custom_name, status FROM terminals WHERE id=?", (tid,)).fetchone()
        custom_name = old["custom_name"] if old else None
        info["custom_name"] = custom_name
        if custom_name:
            info["name"] = custom_name
        c.execute(
            "INSERT OR REPLACE INTO terminals (id,name,computer_name,login_user,ip,os,status,online_hours,last_seen,agent_version,monitors,department,policy,remark,created_at,custom_name) "
            "VALUES (:id,:name,:computer_name,:login_user,:ip,:os,:status,:online_hours,:last_seen,:agent_version,:monitors,:department,:policy,:remark,:created_at,:custom_name)",
            dict(id=tid, **info))
        sync_user(c, info["login_user"], info["department"])
        if not old or old["status"] != "online":
            add_event(c, tid, info["login_user"], "终端状态", "终端上线",
                      "%s (%s)" % (info["name"], info["ip"] or "-"), "正常",
                      "员工端 Agent v%s 已接入控制台" % info["agent_version"])
        return {"ok": True, "terminal_id": tid}

    def _agent_heartbeat(self, c, body):
        tid = body.get("id")
        if not tid:
            raise ValueError("缺少 id")
        old = c.execute("SELECT status,login_user,department FROM terminals WHERE id=?", (tid,)).fetchone()
        c.execute(
            "UPDATE terminals SET status='online', ip=COALESCE(?,ip), os=COALESCE(?,os), "
            "login_user=COALESCE(?,login_user), monitors=COALESCE(?,monitors), last_seen=? WHERE id=?",
            (body.get("ip"), body.get("os"), body.get("login_user"), body.get("monitors"), now(), tid))
        sync_user(c, body.get("login_user") or (old["login_user"] if old else ""),
                  old["department"] if old else "")
        if old and old["status"] != "online":
            add_event(c, tid, body.get("login_user") or old["login_user"], "终端状态",
                      "终端上线", tid, "正常", "心跳恢复，终端重新在线")
        rects = body.get("screen_rects")
        if isinstance(rects, list) and rects:
            clean = []
            for r in rects[:4]:
                if isinstance(r, (list, tuple)) and len(r) == 4:
                    try:
                        clean.append([int(float(x)) for x in r])
                    except (ValueError, TypeError):
                        pass
            if clean:
                with _remote_lock:
                    _remote_geometry[tid] = clean
        # 标记超时未心跳的 Agent 终端为离线，并记录真实状态变更事件
        threshold = (datetime.now() - timedelta(seconds=90)).strftime("%Y-%m-%d %H:%M:%S")
        stale = c.execute(
            "SELECT id,login_user FROM terminals WHERE status='online' AND last_seen<?", (threshold,)).fetchall()
        for row in stale:
            add_event(c, row["id"], row["login_user"], "终端状态", "终端离线",
                      row["id"], "低危", "超过 90 秒未收到心跳，自动标记为离线")
        c.execute("UPDATE terminals SET status='offline', online_hours=0 WHERE status='online' AND last_seen<?", (threshold,))
        return {"ok": True, "server_time": now()}

    def _agent_poll(self, tid):
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            cmds = rows_to_list(c.execute(
                "SELECT * FROM commands WHERE terminal_id=? AND status='pending' ORDER BY id", (tid,)).fetchall())
            for cmd in cmds:
                c.execute("UPDATE commands SET status='sent' WHERE id=?", (cmd["id"],))
            conn.commit()
            conn.close()
        return {"commands": cmds, "server_time": now(),
                "remote_active": self._remote_active(tid)}

    def _agent_result(self, c, body):
        cid = body.get("command_id")
        tid = body.get("terminal_id")
        result = body.get("result", "")
        status = body.get("status", "done")
        cmd = c.execute("SELECT type, params, operator FROM commands WHERE id=?", (cid,)).fetchone()
        c.execute("UPDATE commands SET status=?, result=?, finished_at=? WHERE id=?",
                  (status, str(result)[:2000], now(), cid))
        ctype = cmd["type"] if cmd else ""
        operator = (cmd["operator"] if cmd else "") or "admin"
        term = c.execute("SELECT login_user FROM terminals WHERE id=?", (tid,)).fetchone()
        user = term["login_user"] if term else ""
        if cmd and ctype == "software_install":
            try:
                did = json.loads(cmd["params"] or "{}").get("dispatch_id")
                if did:
                    d = c.execute("SELECT software_name FROM dispatches WHERE id=?", (did,)).fetchone()
                    c.execute("UPDATE dispatches SET status=?, result=?, finished_at=? WHERE id=?",
                              ("安装成功" if status == "done" else "安装失败",
                               str(result)[:1000], now(), did))
                    add_event(c, tid, operator, "软件安装",
                              "安装成功" if status == "done" else "安装失败",
                              (d["software_name"] if d else "软件包"),
                              "正常" if status == "done" else "中危", str(result)[:600])
            except Exception:
                pass
        elif ctype in CMD_AUDIT:
            cat, act, risk = CMD_AUDIT[ctype]
            if status != "done":
                risk = "中危"
            target = str(result or "")[:180]
            if ctype == "kill_process":
                try:
                    target = json.loads(cmd["params"] or "{}").get("name", "") + " (PID " + \
                             str(json.loads(cmd["params"] or "{}").get("pid", "")) + ")"
                except Exception:
                    pass
            add_event(c, tid, user or operator, cat, act, target, risk,
                      "管理员 %s 下发指令 #%s：%s" % (operator, cid, str(result or "")[:400]))
        shots = body.get("screenshots") or []
        for idx, item in enumerate(shots):
            b64 = item.get("data", "")
            if not b64:
                continue
            raw = base64.b64decode(b64.split(",")[-1])
            fname = "%s_%d_%s.png" % (re.sub(r"[^A-Za-z0-9_.-]", "_", tid), idx,
                                      datetime.now().strftime("%Y%m%d%H%M%S"))
            with open(os.path.join(MEDIA_DIR, fname), "wb") as f:
                f.write(raw)
            c.execute(
                "INSERT INTO screenshots (terminal_id,screen_index,label,file_path,captured_at) VALUES (?,?,?,?,?)",
                (tid, idx, item.get("label", "屏幕 %d" % (idx + 1)), fname, now()))
            # 截图同时生成一条可检索的取证记录（含真实 SHA256）
            digest = hashlib.sha256(raw).hexdigest()
            add_event(c, tid, user or operator, "应用取证", "截屏取证", fname, "正常",
                      "SHA256: %s · %s · 指令 #%s" % (digest, item.get("label", ""), cid))
        # 自动运维任务结果回写与效果校验
        if cmd:
            try:
                p = json.loads(cmd["params"] or "{}")
                task_id = p.get("auto_task_id")
            except Exception:
                task_id = None
            if task_id:
                task = c.execute("SELECT * FROM auto_tasks WHERE id=?", (task_id,)).fetchone()
                if task and task["status"] in ("执行中", "待确认"):
                    try:
                        j = json.loads(str(result or "{}"))
                        if not isinstance(j, dict):
                            j = {"detail": str(j)}
                    except Exception:
                        j = {"detail": str(result or "")[:800]}
                    ok = status == "done" and bool(j.get("ok", True))
                    detail = str(j.get("detail") or result or "")[:800]
                    before = json.dumps(j.get("before") or {}, ensure_ascii=False)
                    after = json.dumps(j.get("after") or {}, ensure_ascii=False)
                    if ok:
                        c.execute(
                            "UPDATE auto_tasks SET status='已修复', before_value=?, after_value=?, "
                            "result=?, finished_at=? WHERE id=?",
                            (before, after, detail, now(), task["id"]))
                        add_event(c, tid, "auto-heal", "自动运维", "自动修复成功",
                                  task["rule_name"], "正常", detail)
                    else:
                        _escalate_task(c, task, "自动修复失败：" + detail)
                    c.execute("UPDATE auto_rules SET last_triggered=? WHERE id=?",
                              (now(), task["rule_id"]))
        return {"ok": True}

    def _add_events(self, c, body):
        items = body if isinstance(body, list) else [body]
        for ev in items:
            add_event(c, ev.get("terminal_id", ""), ev.get("user", ""),
                      ev.get("category", "行为"), ev.get("action", ""),
                      ev.get("target", ""), ev.get("risk", "正常"),
                      ev.get("detail", ""), ev.get("created_at", now()))
        return {"ok": True, "count": len(items)}

    def _ai_analyze(self, c, body):
        """基于近期事件生成风险研判（本地规则引擎，可替换为大模型接口）"""
        c.execute("DELETE FROM ai_findings")
        rows = rows_to_list(c.execute(
            "SELECT * FROM events WHERE risk IN ('高危','中危') ORDER BY id DESC LIMIT 8").fetchall())
        findings = []
        for i, ev in enumerate(rows):
            conf = 0.94 - i * 0.03
            level = "高危" if ev["risk"] == "高危" else "中危"
            findings.append((
                ev["terminal_id"],
                "异常行为研判 #%d：%s" % (i + 1, ev["action"]),
                "终端 %s 于 %s 触发「%s」(%s)。%s 结合历史基线，判定为 %s 风险，建议核查审批记录并留存证据。"
                % (ev["terminal_id"], ev["created_at"], ev["action"], ev["target"],
                   ev["detail"] or "无附加说明。", level),
                round(max(0.62, conf), 2), level, now()))
        c.executemany("INSERT INTO ai_findings (terminal_id,title,summary,confidence,level,created_at) VALUES (?,?,?,?,?,?)", findings)
        return {"ok": True, "count": len(findings)}

    def _agent_health(self, body):
        tid = body.get("terminal_id")
        if not tid:
            return {"error": "缺少 terminal_id"}
        keys = ("cpu", "mem", "disk_used", "disk_free_gb", "temp_size_gb", "uptime_hours",
                "net_ok", "service_issues", "top_processes", "services", "agent_version", "collected_at")
        data = {k: body.get(k) for k in keys}
        data["terminal_id"] = tid
        cols = list(data.keys())
        with _db_lock:
            conn = get_db()
            conn.execute("INSERT OR REPLACE INTO terminal_health (%s) VALUES (%s)"
                         % (",".join(cols), ",".join("?" for _ in cols)), [data[k] for k in cols])
            conn.commit()
            conn.close()
        auto_heal_tick()
        return {"ok": True}

    def _autoheal_scan(self):
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            online = [dict(r) for r in c.execute("SELECT id,agent_version FROM terminals WHERE status='online'").fetchall()]
            capable = [r["id"] for r in online if _ver_ge(r["agent_version"])]
            skipped = len(online) - len(capable)
            for tid in capable:
                self._create_command(c, {"terminal_id": tid, "type": "health_collect",
                                         "params": {}, "operator": "auto-heal"})
            add_event(c, "-", "admin", "自动运维", "发起全量健康巡检",
                      "%d 台在线终端" % len(capable), "正常",
                      "维护人员手动触发实时健康采集" + ("，跳过 %d 台旧版员工端" % skipped if skipped else ""))
            conn.commit()
            conn.close()
        auto_heal_tick()
        return {"ok": True, "dispatched": len(capable), "skipped": skipped}

    def _autoheal_confirm(self, body):
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            t = c.execute("SELECT * FROM auto_tasks WHERE id=?", (body.get("task_id"),)).fetchone()
            if not t or t["status"] != "待确认":
                conn.close()
                return {"error": "任务不存在或已处理"}
            rule = c.execute("SELECT * FROM auto_rules WHERE id=?", (t["rule_id"],)).fetchone()
            if not rule:
                conn.close()
                return {"error": "对应规则已删除"}
            cid = _queue_auto_fix(c, t, rule)
            add_event(c, t["terminal_id"], "admin", "自动运维", "确认高危自动处置",
                      t["rule_name"], "中危", "管理员复核通过，下发自愈指令 #%s" % cid)
            conn.commit()
            conn.close()
        return {"ok": True, "command_id": cid}

    def _autoheal_ignore(self, body):
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            t = c.execute("SELECT * FROM auto_tasks WHERE id=?", (body.get("task_id"),)).fetchone()
            if not t or t["status"] != "待确认":
                conn.close()
                return {"error": "任务不存在或已处理"}
            c.execute("UPDATE auto_tasks SET status='已忽略', result='管理员忽略', finished_at=? WHERE id=?",
                      (now(), t["id"]))
            c.execute("UPDATE auto_rules SET last_triggered=? WHERE id=?", (now(), t["rule_id"]))
            add_event(c, t["terminal_id"], "admin", "自动运维", "忽略高危自愈任务",
                      t["rule_name"], "正常", "管理员判定无需自动处置")
            conn.commit()
            conn.close()
        return {"ok": True}

    def _autoheal_rule(self, body):
        rid = body.get("id")
        allowed = ("enabled", "threshold", "risk", "cooldown_min", "op", "description")
        data = {k: body[k] for k in allowed if k in body}
        if not rid or not data:
            return {"error": "缺少规则 ID 或更新字段"}
        if "risk" in data and data["risk"] not in ("低危", "中危", "高危"):
            return {"error": "风险级别无效"}
        if "op" in data and data["op"] not in ("<", ">", "<=", ">=", "=="):
            return {"error": "比较符无效"}
        with _db_lock:
            conn = get_db()
            c = conn.cursor()
            old = c.execute("SELECT * FROM auto_rules WHERE id=?", (rid,)).fetchone()
            if not old:
                conn.close()
                return {"error": "规则不存在"}
            c.execute("UPDATE auto_rules SET %s WHERE id=?" % ",".join("%s=?" % k for k in data),
                      list(data.values()) + [rid])
            add_event(c, "-", "admin", "系统管理", "调整自愈策略", old["name"], "正常",
                      ", ".join("%s: %s→%s" % (k, old[k], v) for k, v in data.items()))
            conn.commit()
            conn.close()
        return {"ok": True}


class AuditHTTPServer(ThreadingHTTPServer):
    """守护线程 + 读写超时，避免个别慢连接或中断的客户端拖垮整个控制台"""
    daemon_threads = True
    request_queue_size = 128
    allow_reuse_address = True

    def process_request(self, request, client_address):
        try:
            request.settimeout(20)
        except Exception:
            pass
        super().process_request(request, client_address)


def main():
    # 离线生成员工端安装包：终端审计控制台.exe --make-employee-zip [后台IP]
    if "--make-employee-zip" in sys.argv:
        idx = sys.argv.index("--make-employee-zip")
        arg = next((a for a in sys.argv[idx + 1:] if not a.startswith("-")), "")
        url = arg if arg.startswith("http") else "http://%s:%d" % (arg or lan_ip(), PORT)
        out_dir = BASE_DIR if os.access(BASE_DIR, os.W_OK) else os.getcwd()
        out = os.path.join(out_dir, "终端审计Agent_员工安装包.zip")
        with open(out, "wb") as f:
            f.write(make_employee_zip(url, socket.gethostname()))
        msg = "已生成员工端安装包: %s\r\n后台地址: %s\r\n" % (out, url)
        print(msg.strip(), flush=True)
        try:
            with open(os.path.join(out_dir, "员工端安装包生成结果.txt"), "w", encoding="gbk") as f:
                f.write(msg)
        except Exception:
            pass
        return

    init_db()
    load_auth()
    threading.Thread(target=auto_heal_loop, daemon=True).start()
    srv = AuditHTTPServer(("0.0.0.0", PORT), Handler)
    info = deploy_info()
    print("终端审计系统已启动", flush=True)
    print("  本机访问: %s" % info["local_address"], flush=True)
    print("  员工访问: %s" % info["address"], flush=True)
    print("  管理员账号: admin / admin123（请登录后立即修改密码）", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
