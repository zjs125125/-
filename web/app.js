/* 终端审计系统 - 控制台前端逻辑（零依赖） */
"use strict";

const NAV = [
  { group: "控制台", items: [
    { id: "overview", label: "审计概览", icon: "grid" },
    { id: "logs", label: "行为日志", icon: "list" },
    { id: "alerts", label: "告警中心", icon: "bell", badge: "pending_alerts" },
    { id: "ai", label: "AI 智能审计", icon: "spark" },
    { id: "aiusage", label: "AI 使用审计", icon: "chat" },
    { id: "realtime", label: "实时屏幕", icon: "screen" },
  ]},
  { group: "终端与资产", items: [
    { id: "terminals", label: "终端管理", icon: "monitor" },
    { id: "software", label: "软件分发", icon: "package" },
    { id: "users", label: "账号管理", icon: "users" },
    { id: "license", label: "授权管理", icon: "key" },
  ]},
  { group: "外发审计", items: [
    { id: "approvals", label: "外发审批", icon: "check", badge: "pending_approvals" },
    { id: "mailbox", label: "外发邮件箱", icon: "mail" },
    { id: "mailaudit", label: "邮件审计", icon: "search" },
    { id: "attachstat", label: "附件大量统计", icon: "chart" },
    { id: "transfer", label: "文件传输追踪", icon: "transfer" },
    { id: "forensics", label: "应用文件取证", icon: "file" },
    { id: "print", label: "打印监控", icon: "printer" },
  ]},
  { group: "辅助与运维", items: [
    { id: "autoheal", label: "自动运维", icon: "spark", badge: "auto_fix_pending" },
    { id: "tickets", label: "IT 工单", icon: "ticket" },
    { id: "shares", label: "共享申请", icon: "share" },
    { id: "deploy", label: "部署中心", icon: "package" },
  ]},
];

const ICONS = {
  grid:'<rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/>',
  list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
  bell:'<path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.7 21a2 2 0 0 1-3.4 0"/>',
  spark:'<path d="M12 2l1.8 5.2L19 9l-5.2 1.8L12 16l-1.8-5.2L5 9l5.2-1.8L12 2zM19 16l.8 2.2L22 19l-2.2.8L19 22l-.8-2.2L16 19l2.2-.8L19 16z"/>',
  chat:'<path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 8.7 8.7 0 0 1-4-.9L3 21l1.9-4.5A8.4 8.4 0 0 1 12 3a8.4 8.4 0 0 1 9 8.5z"/>',
  screen:'<rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/>',
  monitor:'<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M9 21h6M12 17v4"/>',
  package:'<path d="M12 2l9 5v10l-9 5-9-5V7l9-5zM3 7l9 5 9-5M12 12v10"/>',
  users:'<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8"/>',
  key:'<circle cx="8" cy="15" r="4"/><path d="M10.8 12.2L21 2m-4 4l3 3m-5-1l3 3"/>',
  check:'<path d="M9 11l3 3L22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
  mail:'<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 6l10 7 10-7"/>',
  search:'<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
  chart:'<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
  transfer:'<path d="M7 7h13l-3-3M17 17H4l3 3"/>',
  file:'<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8M8 17h6"/>',
  printer:'<path d="M6 9V3h12v6M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><rect x="6" y="14" width="12" height="8"/>',
  ticket:'<path d="M3 7a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v3a2 2 0 0 0 0 4v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-3a2 2 0 0 0 0-4V7z"/><path d="M13 5v2M13 11v2M13 17v2"/>',
  share:'<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 10.6l6.8-4M8.6 13.4l6.8 4"/>',
  lock:'<rect x="4" y="10" width="16" height="11" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/>',
  camera:'<path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"/><circle cx="12" cy="13" r="4"/>',
  alert:'<path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
  power:'<path d="M12 2v10M18.4 6.6a9 9 0 1 1-12.8 0"/>',
  refresh:'<path d="M20 11a8 8 0 1 0-2.3 5.7M20 4v7h-7"/>',
  expand:'<path d="M8 3H3v5M16 3h5v5M8 21H3v-5M16 21h5v-5"/>',
  eye:'<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7-11-7-11-7z"/><circle cx="12" cy="12" r="3"/>',
  plus:'<path d="M12 5v14M5 12h14"/>',
  logout:'<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9"/>',
  cpu:'<rect x="5" y="5" width="14" height="14" rx="2"/><path d="M9 9h6v6H9zM9 1v4M15 1v4M9 19v4M15 19v4M1 9h4M1 15h4M19 9h4M19 15h4"/>',
  moon:'<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
};

const CMD_LABELS = {
  lock_screen:"立即锁屏", unlock_screen:"解锁屏幕", screenshot:"保存截图",
  popup:"弹出提示", wake:"唤醒屏幕", processes:"获取进程列表",
  kill_process:"结束进程", remote_desktop:"远程桌面",
  screen_refresh:"刷新屏幕", live_start:"开启实时监控", live_stop:"停止实时监控",
  remote_start:"开启远程桌面", remote_stop:"结束远程桌面",
  software_install:"软件自动安装",
  auto_fix:"自动修复执行", health_collect:"健康巡检采集",
};
const AUTO_ACTIONS = {
  clean_temp:"清理临时文件与回收站", flush_dns:"刷新 DNS 缓存",
  restart_service:"恢复关键系统服务", diagnose_processes:"诊断高占用进程",
  kill_top_process:"结束高占用非系统进程", reconnect:"重连控制台",
  create_ticket:"生成人工运维工单",
};

const state = {
  data: {}, activeNav: "realtime", selectedTerminalId: "",
  autoRefresh: false, desensitize: "脱敏(高清洗)", screenMode: "multi",
  liveId: "", liveFps: 2, liveQuality: "hd", liveSince: 0,
  remoteId: "", remoteRects: [], remoteInput: null,
  deployInfo: null, identityVerified: 0,
  activeScreen: 0, filters: {}, search: "", page: 1,
};

const LIVE_QUALITY = {
  hd: { label: "高清", max_w: 1920, quality: 90 },
  std: { label: "标准", max_w: 1280, quality: 80 },
  smooth: { label: "流畅", max_w: 960, quality: 65 },
};
const liveParams = () => {
  const q = LIVE_QUALITY[state.liveQuality] || LIVE_QUALITY.hd;
  return { fps: state.liveFps, max_w: q.max_w, quality: q.quality };
};

// 实时画面采用短连接逐帧拉取：不维持长连接，标签页不会一直转圈，断流可自动恢复
const BLANK_PIXEL = "data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7";
const _livePoll = { timer: null, gen: 0, urls: {}, lastOk: 0, reconnectAt: 0, stalled: false };

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;" }[c]));
const icon = (name) => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${ICONS[name] || ""}</svg>`;
const fmtTime = (s) => (s || "").replace("T", " ").slice(5, 19);
const weekNames = ["周日","周一","周二","周三","周四","周五","周六"];

async function api(path, method = "GET", body) {
  const opt = { method, headers: { "Content-Type": "application/json" }, credentials: "same-origin" };
  if (body !== undefined) opt.body = JSON.stringify(body);
  const res = await fetch(path, opt);
  const data = await res.json().catch(() => ({}));
  if (res.status === 401 && path !== "/api/login") {
    showLogin();
    const err = new Error("未登录"); err.status = 401; throw err;
  }
  if (data && data.error) throw new Error(data.error);
  return data;
}

function showLogin() {
  $("#main").innerHTML = `
    <div class="login-wrap">
      <div class="login-box">
        <div class="login-brand">${icon("lock")}<span>终端审计系统</span></div>
        <div class="login-sub">终端审计高防 · 管理控制台</div>
        <form id="login-form">
          <div class="form-row"><label>管理员账号</label><input type="text" id="login-user" value="admin" autocomplete="username"></div>
          <div class="form-row"><label>登录密码</label><input type="password" id="login-pass" placeholder="请输入密码" autocomplete="current-password"></div>
          <div id="login-err" class="login-err"></div>
          <button class="btn primary" style="width:100%;height:34px;margin-top:6px" type="submit">登 录</button>
        </form>
        <div class="login-tip">默认账号 admin / admin123，首次登录后请点击右上角 admin 修改密码</div>
      </div>
    </div>`;
  $("#login-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    try {
      await api("/api/login", "POST", { username: $("#login-user").value.trim(), password: $("#login-pass").value });
      await refreshData(); render();
    } catch (err) {
      $("#login-err").textContent = err.message;
    }
  });
  setTimeout(() => $("#login-pass")?.focus(), 50);
}

function toast(msg) {
  const el = $("#toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => el.classList.remove("show"), 2600);
}

async function refreshData() {
  try {
    state.data = await api("/api/bootstrap");
    const ts = state.data.terminals || [];
    if (!ts.some(t => t.id === state.selectedTerminalId)) {
      state.selectedTerminalId = (ts.find(t => t.status === "online") || ts[0] || {}).id || "";
    }
    renderSidebar();
  } catch (e) {
    if (e.status !== 401) toast("连接服务失败：" + e.message);
  }
}

function clockTick() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, "0");
  $("#clock").innerHTML = `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}&nbsp;&nbsp;${weekNames[d.getDay()]} ${p(d.getMonth()+1)}/${p(d.getDate())}`;
}

/* ================= 侧栏 ================= */
function renderSidebar() {
  const stats = state.data.stats || {};
  let html = "";
  for (const g of NAV) {
    html += `<div class="nav-group"><div class="nav-group-title">${g.group}</div>`;
    for (const it of g.items) {
      const badge = it.badge && stats[it.badge] > 0 ? `<span class="nav-badge">${stats[it.badge]}</span>` : "";
      html += `<button class="nav-item ${state.activeNav === it.id ? "active" : ""}" data-nav="${it.id}">${icon(it.icon)}<span>${it.label}</span>${badge}</button>`;
    }
    html += "</div>";
  }
  html += `<div class="nav-bottom"><button class="nav-item" data-action="logout">${icon("logout")}<span>退出登录</span></button></div>`;
  $("#sidebar").innerHTML = html;
}

/* ================= 路由与页面 ================= */
function render() {
  renderSidebar();
  const main = $("#main");
  switch (state.activeNav) {
    case "realtime": main.innerHTML = renderRealtime(); bindRealtime(); syncLivePolling(); break;
    case "overview": main.innerHTML = renderOverview(); stopLivePolling(); break;
    case "autoheal": main.innerHTML = renderAutoHeal(); stopLivePolling(); break;
    case "ai": main.innerHTML = renderAI(); break;
    case "attachstat": main.innerHTML = renderAttachStat(); break;
    case "software": main.innerHTML = renderSoftware(); break;
    case "license": main.innerHTML = renderLicense(); break;
    case "deploy": main.innerHTML = renderDeploy(); bindDeploy(); break;
    default: main.innerHTML = renderTablePage(PAGES[state.activeNav]);
  }
  if (state.activeNav !== "realtime") stopLivePolling();
}

function pageHead(title, sub, actions = "") {
  return `<div class="page-head"><div class="page-title">${title}${sub ? `<span class="sub">${sub}</span>` : ""}</div><div class="head-actions">${actions}</div></div>`;
}

/* ================= 部署中心 ================= */
function bindDeploy() {
  if (state.deployInfo) return;
  api("/api/deploy/info").then(d => { state.deployInfo = d; if (state.activeNav === "deploy") render(); }).catch(() => {});
}

function renderDeploy() {
  const d = state.deployInfo || {};
  const addr = d.address || (location.host ? "http://" + location.host : "http://<本机局域网IP>:8765");
  const ready = d.template_ready !== false;
  const btn = `<button class="btn primary" data-action="download-employee-zip">${icon("package")} 下载员工端安装包</button>`;
  return `${pageHead("部署中心", "管理端与员工端分发", btn)}
    <div class="page-body">
      <div class="kpi-grid">
        <div class="kpi-card"><div class="kpi-label">员工访问后台地址</div>
          <div class="kpi-val" style="font-size:17px;word-break:break-all;color:var(--accent2)">${esc(addr)}</div>
          <div class="kpi-foot">本机管理：${esc(d.local_address || "http://127.0.0.1:8765")} · 主机名 ${esc(d.hostname || "-")}</div></div>
        <div class="kpi-card"><div class="kpi-label">员工端安装包模板</div>
          <div class="kpi-val ${ready ? "green" : "red"}" style="font-size:20px">${ready ? "已就绪" : "缺失"}</div>
          <div class="kpi-foot">下载时自动写入上面的后台地址</div></div>
        <div class="kpi-card"><div class="kpi-label">当前终端在线</div>
          <div class="kpi-val green">${(state.data.terminals || []).filter(t => t.status === "online").length} / ${(state.data.terminals || []).length}</div>
          <div class="kpi-foot">员工安装后自动注册到后台</div></div>
      </div>
      <div class="panel-grid">
        <div class="card"><div class="card-title">员工端分发步骤 <span class="sub">无需安装 Python</span></div>
          <div style="font-size:12px;line-height:2;color:var(--text2)">
            <div><b>1.</b> 点右上角「下载员工端安装包」，得到已配置好地址的 zip 文件。</div>
            <div><b>2.</b> 把 zip 发给员工（公司群 / 共享盘 / U 盘均可）。</div>
            <div><b>3.</b> 员工解压后右键「一键安装.bat」→ 以管理员身份运行，即可后台静默上线并开机自启。</div>
            <div><b>4.</b> 回到「终端管理」或「实时屏幕」即可看到该电脑，点「实时监控」查看连续画面。</div>
          </div>
          <div style="margin-top:14px;display:flex;gap:8px;flex-wrap:wrap">${btn}
            <button class="btn" data-action="copy-deploy-addr">复制后台地址</button></div>
          <div class="op-note">也可在管理端文件夹运行「生成员工端安装包.bat」离线生成。后台 IP 变化后，员工运行安装包里的「修改服务器地址.bat」即可，无需重装。</div>
        </div>
        <div class="card"><div class="card-title">部署检查与安全建议</div>
          <div style="font-size:12px;line-height:1.9;color:var(--text2)">
            <div>· 首次部署请以管理员身份运行管理端「放行防火墙(管理员运行).bat」，放行 TCP 8765。</div>
            <div>· 员工电脑需与后台网络互通；若分 VLAN 需让网络管理员放行 8765。</div>
            <div>· 建议将后台电脑设为静态 IP 或 DHCP 保留地址；IP 变化时重新下载员工端安装包即可。</div>
            <div>· 默认管理员密码为 admin123，<b style="color:var(--accent2)">正式使用前请务必修改</b>。</div>
            <div>· 当前为内网 HTTP 通信，如需跨公网部署请置于 VPN 内或加 HTTPS 反向代理。</div>
          </div>
          <div style="margin-top:14px"><button class="btn" data-action="modal" data-modal="password">${icon("lock")} 修改管理员密码</button></div>
          <div class="op-note">数据目录：${esc(d.data_dir || "管理端/data")}</div>
        </div>
      </div>
    </div>`;
}

/* ================= 实时屏幕（主界面） ================= */
function selectedTerminal() {
  const ts = state.data.terminals || [];
  return ts.find(t => t.id === state.selectedTerminalId) || ts[0] || null;
}

function cmdStatusTag(status) {
  const map = { pending:"<span class='tag muted'>待下发</span>", sent:"<span class='tag low'>已下发</span>",
                done:"<span class='tag ok'>已完成</span>", failed:"<span class='tag high'>失败</span>" };
  return map[status] || `<span class="tag muted">${esc(status)}</span>`;
}

function renderRealtime() {
  const terms = state.data.terminals || [];
  const sel = selectedTerminal();
  const online = terms.filter(t => t.status === "online").length;
  const shots = sel ? (state.data.screenshots || []).filter(s => s.terminal_id === sel.id) : [];

  const termHtml = terms.map(t => `
    <button class="term-item ${sel && t.id === sel.id ? "active" : ""}" data-action="select-term" data-id="${esc(t.id)}">
      <span class="status-dot ${t.status === "online" ? "ok" : "off"} dot"></span>
      <span style="min-width:0"><span class="name">${esc(t.name)}</span>
        <span class="sub">${esc(t.computer_name || t.ip)}${t.status === "offline" ? '<span class="off-tag">离线</span>' : ""}</span>
      </span>
    </button>`).join("");

  const isRemote = !!(state.remoteId && sel && state.remoteId === sel.id);
  const isLive = isRemote || !!(state.liveId && sel && state.liveId === sel.id);
  const liveCount = Math.min(4, Math.max(1, Number(sel?.monitors || 1)));
  const visibleShots = isLive
    ? Array.from({ length: state.screenMode === "single" ? 1 : liveCount }, (_, i) => ({ label: "屏幕 " + (i + 1) }))
    : (state.screenMode === "single" ? shots.slice(0, 1) : shots);
  const screenCards = visibleShots.length ? visibleShots.map((s, i) => `
    <div class="screen-card ${state.activeScreen === i ? "active" : ""} ${isRemote ? "remote-control" : ""}" data-action="focus-screen" data-idx="${i}" ${isRemote ? `data-remote-idx="${i}" tabindex="0"` : ""}>
      <img ${isLive ? `class="live-img" data-live-idx="${i}"` : ""} src="${isLive
        ? (_livePoll.urls[i] || BLANK_PIXEL)
        : `/media/${encodeURIComponent(s.file_path)}?t=${encodeURIComponent(s.captured_at)}`}" alt="${esc(s.label)}">
      ${isLive ? `<div class="live-wait" data-live-wait="${i}" ${_livePoll.urls[i] ? 'style="display:none"' : ""}>${icon("screen")}<div class="live-wait-msg">${sel.status === "offline" ? "终端已离线，实时画面中断" : "正在等待终端回传实时画面…"}</div><div class="live-wait-sub">若长时间无画面，请确认员工端已安装最新版并在线</div></div>` : ""}
      <div class="screen-caption"><span class="label">${isRemote ? '<span class="live-badge remote-badge">远程桌面</span> ' : (isLive ? '<span class="live-badge">LIVE</span> ' : "")}${esc(s.label)}</span><span class="screen-no">屏幕 ${i + 1}</span></div>
    </div>`).join("") : `
    <div style="grid-column:1/-1">
      <div class="screen-placeholder">
        ${icon("screen")}
        <div>${sel ? (sel.status === "offline" ? "终端离线，暂无实时画面" : "等待终端回传实时画面...") : "请选择终端"}</div>
        ${sel && sel.status === "online" ? '<button class="btn sm primary" data-action="live-toggle">开启实时监控</button>' : ""}
      </div>
    </div>`;

  const infoRows = sel ? [
    ["计算机名", esc(sel.computer_name)],
    ["登录用户名", esc(sel.login_user)],
    ["IP地址", esc(sel.ip)],
    ["登陆用户", esc((sel.login_user || "").split("\\").pop())],
    ["操作系统", esc(sel.os)],
    ["在线状态", sel.status === "online" ? `在线 - ${sel.online_hours || 0.1}小时` : "离线", sel.status],
    ["最后上线", esc(sel.last_seen)],
    ["Agent版本", esc(sel.agent_version || "-")],
    ["所属部门", esc(sel.department || "-")],
  ].map(([k, v, cls]) => `<div class="info-row"><span class="k">${k}</span><span class="v ${cls || ""}">${v}</span></div>`).join("") : "";

  const opBtn = (label, ic, type, extra = "") =>
    `<button class="op-btn" data-action="cmd" data-type="${type}" ${extra}>${icon(ic)}<span>${label}</span></button>`;

  const cmds = sel ? (state.data.commands || []).filter(c => c.terminal_id === sel.id).slice(0, 10) : [];
  const cmdHtml = cmds.length ? cmds.map(c => `
    <div class="cmd-item">
      <div class="t">${esc(CMD_LABELS[c.type] || c.type)} ${cmdStatusTag(c.status)}</div>
      <div class="m">${fmtTime(c.created_at)} ${c.result ? "· " + esc(c.result.slice(0, 40)) : ""}</div>
    </div>`).join("") : `<div class="empty" style="padding:14px 0">暂无记录</div>`;

  return `
    <div class="screen-workspace">
      <section class="term-col">
        <div class="col-head"><span>终端列表</span><span class="count">${online} / ${terms.length}</span></div>
        <div class="term-list">${termHtml}</div>
      </section>
      <section class="viewer-col">
        <div class="viewer-head">
          <div class="viewer-title">${sel ? `${esc(sel.name)} - ${esc(sel.computer_name)} - ${esc((sel.login_user || "").split("\\").pop())}` : "未选择终端"}</div>
          <div class="viewer-toolbar">
            <button class="tool-btn ${isLive ? "on" : ""}" data-action="live-toggle" title="连续实时画面">${isLive ? "● 实时监控中" : "实时监控"}</button>
            ${isLive ? `<select class="tool-btn" data-action="live-fps" title="实时帧率">
              ${[1, 2, 3].map(v => `<option value="${v}" ${state.liveFps === v ? "selected" : ""}>${v} fps</option>`).join("")}
            </select>` : ""}
            ${isLive ? `<select class="tool-btn" data-action="live-quality" title="画面清晰度">
              ${Object.entries(LIVE_QUALITY).map(([k, q]) => `<option value="${k}" ${state.liveQuality === k ? "selected" : ""}>${q.label}</option>`).join("")}
            </select>` : ""}
            <button class="tool-btn" data-action="screen-mode" title="切换单屏/多屏">${isLive ? liveCount : (shots.length || 1)} 屏幕</button>
            <button class="tool-btn" data-action="cmd" data-type="screen_refresh">${icon("refresh")}刷新</button>
            <select class="tool-btn" data-action="desensitize" title="画面脱敏级别">
              ${["关闭","轻度脱敏","脱敏(高清洗)"].map(v => `<option value="${v}" ${state.desensitize === v ? "selected" : ""}>${v}</option>`).join("")}
            </select>
            <button class="tool-btn ${state.autoRefresh ? "on" : ""}" data-action="auto-refresh">自动</button>
            <button class="tool-btn" data-action="cmd" data-type="wake">立即唤醒</button>
            ${isRemote ? `<button class="tool-btn" data-action="remote-text">发送文字</button><button class="tool-btn on" data-action="remote-stop">■ 结束远程桌面</button>` : `<button class="tool-btn" data-action="exit-remote">退出远程</button>`}
            <button class="tool-btn" data-action="modal" data-modal="face">身份复核</button>
            <button class="tool-btn" data-action="fullscreen">${icon("expand")}全屏</button>
          </div>
        </div>
        ${isRemote ? `<div class="remote-bar"><span class="dot" style="background:#e5453c"></span><b>远程桌面控制中</b> · 点击画面即可操作鼠标与键盘，输入中文请用「发送文字」，按 Esc 或「结束远程桌面」退出</div>` : ""}
        <div class="screen-grid ${state.screenMode === "single" ? "single" : ""} ${isRemote ? "remote-grid" : ""}">${screenCards}</div>
      </section>
      <aside class="inspector">
        <div class="insp-sec">
          <div class="insp-title">终端信息</div>
          ${infoRows}
        </div>
        <div class="insp-sec">
          <div class="insp-title">远程操作</div>
          <div class="op-grid">
            ${opBtn("立即锁屏", "lock", "lock_screen")}
            ${opBtn("保存截图", "camera", "screenshot")}
            ${opBtn("弹出提示", "alert", "popup")}
            ${opBtn("锁定屏幕", "lock", "lock_screen")}
            ${opBtn("唤醒屏幕", "power", "wake")}
            ${opBtn("结束进程", "cpu", "processes")}
            ${opBtn("刷新画面", "refresh", "screen_refresh")}
            ${opBtn("远程桌面", "screen", "remote_desktop")}
          </div>
          <div class="op-note">仅对已安装 Agent 的终端生效；解锁、弹窗与内网权限受终端策略限制。</div>
        </div>
        <div class="insp-sec" style="flex:1">
          <div class="insp-title">指令记录 <span class="tag muted">${cmds.length}</span></div>
          <div class="cmd-log">${cmdHtml}</div>
        </div>
      </aside>
    </div>`;
}

let _remoteBuf = [];
let _remoteTimer = null;
let _remoteSending = false;

function queueRemote(ev, immediate = false) {
  if (!state.remoteId) return;
  _remoteBuf.push(ev);
  if (_remoteBuf.length > 80) _remoteBuf.splice(0, _remoteBuf.length - 80);
  if (immediate) flushRemote();
  else if (!_remoteTimer) _remoteTimer = setTimeout(flushRemote, 50);
}

async function flushRemote() {
  clearTimeout(_remoteTimer); _remoteTimer = null;
  // 串行发送，避免高频键鼠事件堆积并发请求拖慢浏览器与服务端
  if (_remoteSending || !state.remoteId) return;
  const events = _remoteBuf.splice(0, _remoteBuf.length);
  if (!events.length) return;
  _remoteSending = true;
  try {
    await api("/api/remote/input", "POST", { terminal_id: state.remoteId, events });
  } catch (e) {
    if (/过期/.test(e.message || "")) stopRemoteDesktop();
    else if (_remoteBuf.length < 120) _remoteBuf.unshift(...events.slice(0, 60));
  } finally {
    _remoteSending = false;
    if (_remoteBuf.length && state.remoteId) _remoteTimer = setTimeout(flushRemote, 50);
  }
}

/* ================= 实时画面：短连接逐帧拉取 ================= */
function liveVisibleIndices() {
  const sel = selectedTerminal();
  if (!sel) return [];
  const count = Math.min(4, Math.max(1, Number(sel.monitors || 1)));
  return state.screenMode === "single" ? [0] : Array.from({ length: count }, (_, i) => i);
}

function setLiveWait(idx, msg) {
  document.querySelectorAll(`[data-live-wait="${idx}"]`).forEach(el => {
    el.style.display = "";
    const m = el.querySelector(".live-wait-msg");
    if (m && msg) m.textContent = msg;
  });
}

function hideLiveWait(idx) {
  document.querySelectorAll(`[data-live-wait="${idx}"]`).forEach(el => { el.style.display = "none"; });
}

function stopLivePolling() {
  clearTimeout(_livePoll.timer);
  _livePoll.timer = null;
  _livePoll.gen++;
  _livePoll.lastOk = 0;
  _livePoll.stalled = false;
  Object.values(_livePoll.urls).forEach(u => URL.revokeObjectURL(u));
  _livePoll.urls = {};
}

function syncLivePolling() {
  if (!state.liveId || state.activeNav !== "realtime") { stopLivePolling(); return; }
  // 复用已缓存的上一帧，避免 render 重建 DOM 时画面闪黑
  document.querySelectorAll(".live-img").forEach(img => {
    const i = img.dataset.liveIdx;
    if (_livePoll.urls[i] && img.src !== _livePoll.urls[i]) img.src = _livePoll.urls[i];
    if (_livePoll.urls[i]) hideLiveWait(i);
  });
  const m = $("#modal-live-img");
  if (m && _livePoll.urls[m.dataset.liveIdx]) {
    m.src = _livePoll.urls[m.dataset.liveIdx];
    const w = $("#modal-live-wait");
    if (w) w.style.display = "none";
  }
  if (!_livePoll.timer) {
    _livePoll.lastOk = Date.now();
    runLivePoll(_livePoll.gen);
  }
}

async function fetchLiveFrame(tid, idx, gen) {
  const ctrl = new AbortController();
  const to = setTimeout(() => ctrl.abort(), 4000);
  try {
    const resp = await fetch(`/api/live/frame?terminal_id=${encodeURIComponent(tid)}&idx=${idx}&t=${Date.now()}`,
      { signal: ctrl.signal, credentials: "same-origin", cache: "no-store" });
    if (_livePoll.gen !== gen || state.liveId !== tid) return;
    if (resp.status === 204) return;
    if (!resp.ok) throw new Error("HTTP " + resp.status);
    const blob = await resp.blob();
    if (blob.size < 100) return;
    const url = URL.createObjectURL(blob);
    const old = _livePoll.urls[idx];
    _livePoll.urls[idx] = url;
    document.querySelectorAll(`.live-img[data-live-idx="${idx}"], #modal-live-img[data-live-idx="${idx}"]`).forEach(img => { img.src = url; });
    if (old) URL.revokeObjectURL(old);
    hideLiveWait(idx);
    if (idx === (state.activeScreen || 0)) { const w = $("#modal-live-wait"); if (w) w.style.display = "none"; }
    _livePoll.lastOk = Date.now();
    if (_livePoll.stalled) {
      _livePoll.stalled = false;
      toast("实时画面已恢复");
    }
  } catch (e) {
    // 单帧失败静默跳过，由看门狗统一判断断流
  } finally {
    clearTimeout(to);
  }
}

async function reconnectLiveStream() {
  const tid = state.liveId;
  if (!tid) return;
  try {
    if (state.remoteId === tid) await api("/api/remote/start", "POST", { terminal_id: tid, ...liveParams() });
    else await api("/api/live/start", "POST", { terminal_id: tid, ...liveParams() });
    state.liveSince = Date.now();
    _livePoll.lastOk = Date.now();
  } catch (e) {}
}

async function runLivePoll(gen) {
  if (gen !== _livePoll.gen) return;
  const tid = state.liveId;
  if (!tid || state.activeNav !== "realtime") { stopLivePolling(); return; }
  const idxs = liveVisibleIndices();
  await Promise.all(idxs.map(i => fetchLiveFrame(tid, i, gen)));
  if (gen !== _livePoll.gen) return;
  const age = Date.now() - _livePoll.lastOk;
  if (age > 6000) {
    if (!_livePoll.stalled) {
      _livePoll.stalled = true;
      idxs.forEach(i => setLiveWait(i, "画面连接中断，正在自动重连…"));
      const w = $("#modal-live-wait");
      if (w) { w.style.display = ""; const m = w.querySelector(".live-wait-msg"); if (m) m.textContent = "画面连接中断，正在自动重连…"; }
    }
    if (age > 14000 && Date.now() - _livePoll.reconnectAt > 12000) {
      _livePoll.reconnectAt = Date.now();
      await reconnectLiveStream();
    }
  }
  const delay = Math.max(180, Math.round(1000 / Math.max(1, state.liveFps)));
  _livePoll.timer = setTimeout(() => runLivePoll(gen), delay);
}

function remotePoint(card, e) {
  const img = card.querySelector("img");
  const r = img ? img.getBoundingClientRect() : null;
  if (!r || !r.width || !r.height) return null;
  const rects = state.remoteRects || [];
  const rect = rects[Number(card.dataset.remoteIdx)] || rects[0] || [0, 0, 1920, 1080];
  const rx = Math.max(0, Math.min(1, (e.clientX - r.left) / r.width));
  const ry = Math.max(0, Math.min(1, (e.clientY - r.top) / r.height));
  return { x: Math.round(rect[0] + rx * (rect[2] - rect[0])),
           y: Math.round(rect[1] + ry * (rect[3] - rect[1])) };
}

function bindRealtime() {
  // 双击屏幕放大
  document.querySelectorAll(".screen-card").forEach(el => {
    el.addEventListener("dblclick", () => { state.activeScreen = Number(el.dataset.idx); openFullscreen(); });
  });
  // 等待遮罩由逐帧轮询器在收到真实帧后隐藏（占位像素的 load 不代表画面已就绪）
  // 远程桌面：鼠标与滚轮事件注入
  let lastMove = 0;
  document.querySelectorAll(".screen-card.remote-control").forEach(card => {
    const btnName = (b) => b === 2 ? "right" : (b === 1 ? "middle" : "left");
    card.addEventListener("mousedown", (e) => {
      e.preventDefault(); card.focus();
      const p = remotePoint(card, e);
      if (p) queueRemote({ type: "button", button: btnName(e.button), down: true, x: p.x, y: p.y }, true);
    });
    card.addEventListener("mouseup", (e) => {
      e.preventDefault();
      const p = remotePoint(card, e);
      if (p) queueRemote({ type: "button", button: btnName(e.button), down: false, x: p.x, y: p.y }, true);
    });
    card.addEventListener("mousemove", (e) => {
      const t = Date.now();
      if (t - lastMove < 60) return;
      lastMove = t;
      const p = remotePoint(card, e);
      if (p) queueRemote({ type: "move", x: p.x, y: p.y });
    });
    card.addEventListener("wheel", (e) => {
      e.preventDefault();
      queueRemote({ type: "wheel", delta: (e.deltaY > 0 ? 120 : -120) }, true);
    }, { passive: false });
    card.addEventListener("contextmenu", (e) => e.preventDefault());
  });
}

function bindRemoteKeyboard() {
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && state.remoteId) { stopRemoteDesktop(); return; }
    if (!state.remoteId) return;
    if (($("#modal-root")?.innerHTML || "").trim()) return;
    if (/INPUT|TEXTAREA|SELECT/.test(e.target?.tagName || "")) return;
    if (["Tab", " ", "Backspace", "ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight"].includes(e.key)) e.preventDefault();
    queueRemote({ type: "key", key: e.key, down: true }, true);
  });
  document.addEventListener("keyup", (e) => {
    if (!state.remoteId) return;
    if (/INPUT|TEXTAREA|SELECT/.test(e.target?.tagName || "")) return;
    queueRemote({ type: "key", key: e.key, down: false }, true);
  });
}

async function startRemoteDesktop() {
  const sel = selectedTerminal();
  if (!sel) { toast("请先选择终端"); return; }
  if (sel.status !== "online") { toast("该终端离线，无法远程控制"); return; }
  if (state.liveId && state.liveId !== sel.id) await stopLive();
  try {
    const st = await api("/api/remote/status?terminal_id=" + encodeURIComponent(sel.id));
    state.remoteRects = st.rects || [];
    const res = await api("/api/remote/start", "POST", { terminal_id: sel.id, ...liveParams() });
    state.remoteId = sel.id;
    state.liveId = sel.id;
    state.liveSince = Date.now();
    _livePoll.lastOk = Date.now(); _livePoll.reconnectAt = 0;
    toast("已进入远程桌面：点击画面操作，Esc 退出");
    render();
    if (res.fps) state.liveFps = res.fps;
  } catch (e) { toast("进入远程桌面失败：" + e.message); }
}

async function stopRemoteDesktop(silent = false) {
  const tid = state.remoteId;
  state.remoteId = "";
  state.remoteRects = [];
  _remoteBuf = [];
  clearTimeout(_remoteTimer); _remoteTimer = null;
  if (tid) {
    try { await api("/api/remote/stop", "POST", { terminal_id: tid }); } catch (e) {}
  }
  await stopLive();
  if (!silent) toast("已结束远程桌面控制");
}

/* ================= 审计概览 ================= */
/* ================= 自动运维 / IT 故障自愈 ================= */
function renderAutoHeal() {
  const s = state.data.stats || {};
  const rules = state.data.auto_rules || [];
  const tasks = state.data.auto_tasks || [];
  const health = state.data.terminal_health || [];
  const terms = state.data.terminals || [];
  const hmap = Object.fromEntries(health.map(h => [h.terminal_id, h]));
  const kpi = (label, val, cls, foot) =>
    `<div class="kpi-card"><div class="kpi-label">${label}</div><div class="kpi-val ${cls || ""}">${val}</div><div class="kpi-foot">${foot}</div></div>`;
  const m = (label, val, warn) =>
    `<div class="ah-metric ${warn ? "warn" : ""}"><span>${label}</span><b>${val}</b></div>`;

  const verOk = (v) => String(v || "0").split(".").map(Number).concat([0,0,0]).slice(0,3)
    .reduce((a,b) => a * 1000 + b, 0) >= 3003000;
  const cards = terms.map(t => {
    const h = hmap[t.id];
    const off = t.status === "offline";
    const capable = verOk(h?.agent_version || t.agent_version);
    return `<div class="ah-card">
      <div class="ah-card-head">
        <span><span class="status-dot ${off ? "off" : "ok"} dot"></span> ${esc(t.name || t.id)}</span>
        ${off || !capable ? "" : `<button class="btn sm" data-action="scan-term" data-id="${esc(t.id)}">${icon("refresh")} 巡检</button>`}
      </div>
      <div class="ah-card-sub">${esc(t.id)} · Agent ${esc(h?.agent_version || t.agent_version || "-")}</div>
      ${h ? `<div class="ah-metrics">
        ${m("CPU", (h.cpu ?? "-") + "%", h.cpu > 85)}
        ${m("内存", (h.mem ?? "-") + "%", h.mem > 85)}
        ${m("系统盘可用", (h.disk_free_gb ?? "-") + " GB", h.disk_free_gb < 10)}
        ${m("临时文件", (h.temp_size_gb ?? "-") + " GB", h.temp_size_gb > 3)}
        ${m("服务异常", String(h.service_issues ?? "-"), h.service_issues > 0)}
        ${m("控制台连通", h.net_ok == 0 ? "异常" : "正常", h.net_ok == 0)}
      </div>
      <div class="ah-card-foot">采集于 ${fmtTime(h.collected_at)} · 运行 ${h.uptime_hours ?? "-"} 小时</div>`
        : `<div class="ah-card-foot">${off ? "终端离线，暂无法采集健康指标" : (capable ? "等待员工端上报健康数据" : "员工端版本过旧（需 v3.3.0 及以上才支持健康采集与自动自愈）")}</div>`}
    </div>`;
  }).join("");

  const ruleRows = rules.map(r => `<tr>
    <td><b>${esc(r.name)}</b><div class="ah-sub">${esc(r.description || "")}</div></td>
    <td>${esc(r.category || "-")}</td>
    <td><code>${esc(r.metric)} ${esc(r.op)} ${esc(r.threshold)}</code></td>
    <td>${esc(AUTO_ACTIONS[r.action] || r.action)}</td>
    <td>${levelTag(r.risk)}</td>
    <td>${r.cooldown_min} 分钟</td>
    <td>${r.last_triggered ? fmtTime(r.last_triggered) : "-"}</td>
    <td><div class="row-actions">
      <button class="btn sm ${r.enabled ? "active" : ""}" data-action="toggle-rule" data-id="${r.id}" data-enabled="${r.enabled}">${r.enabled ? "已启用" : "已停用"}</button>
      <button class="btn sm" data-action="edit-rule" data-id="${r.id}">调整</button>
    </div></td>
  </tr>`).join("");

  const taskStatus = (v) => {
    const cls = v === "已修复" ? "ok" : v === "待确认" ? "high" : v === "执行中" ? "low" :
                v === "失败转工单" ? "mid" : v === "已转工单" ? "purple" : "muted";
    return `<span class="tag ${cls}">${esc(v)}</span>`;
  };
  const taskRows = tasks.map(t => `<tr>
    <td>${fmtTime(t.created_at)}</td>
    <td>${esc(t.terminal_id)}</td>
    <td>${esc(t.rule_name)}</td>
    <td><code>${esc(t.before_value || "")}</code></td>
    <td>${esc(AUTO_ACTIONS[t.action] || t.action)}</td>
    <td>${taskStatus(t.status)}</td>
    <td><span class="ellip" style="max-width:380px" title="${esc(t.result || "")}">${esc((t.after_value && t.after_value !== "{}" ? t.after_value + " · " : "") + (t.result || ""))}</span></td>
    <td><div class="row-actions">
      ${t.status === "待确认" ? `<button class="btn sm primary" data-action="confirm-task" data-id="${t.id}">确认执行</button><button class="btn sm" data-action="ignore-task" data-id="${t.id}">忽略</button>` : ""}
    </div></td>
  </tr>`).join("");

  return `${pageHead("自动运维", "IT 故障自愈 · 低中危自动执行，高危人工确认",
    `<button class="btn primary" data-action="autoheal-scan">${icon("refresh")} 立即巡检全部终端</button>`)}
  <div class="page-body">
    <div class="kpi-grid">
      ${kpi("自动修复成功", s.auto_fix_ok || 0, "green", "已验证终端回执")}
      ${kpi("待人工确认", s.auto_fix_pending || 0, "red", "高危动作需复核后执行")}
      ${kpi("失败转工单", s.auto_fix_failed || 0, "accent", "自动升级人工处理")}
      ${kpi("健康数据终端", s.health_reported || 0, "", "每 60 秒真实采集")}
      ${kpi("启用自愈规则", rules.filter(r => r.enabled).length + " / " + rules.length, "", "可在下方调整阈值与开关")}
    </div>
    <div class="card" style="margin-bottom:14px">
      <div class="card-title">终端实时健康 <span class="sub">CPU / 内存 / 磁盘 / 服务 / 网络均来自员工端真实采集</span></div>
      <div class="ah-grid">${cards || '<div class="empty">暂无终端，请先安装员工端 Agent</div>'}</div>
    </div>
    <div class="card" style="margin-bottom:14px">
      <div class="card-title">自愈策略规则 <span class="sub">运维策略配置，非业务数据；调整后即时生效</span></div>
      <div class="table-wrap"><table><thead><tr>
        <th>规则</th><th>类别</th><th>触发条件</th><th>自动动作</th><th>风险</th><th>冷却</th><th>最近触发</th><th>操作</th>
      </tr></thead><tbody>${ruleRows || '<tr><td colspan="8" class="empty">暂无规则</td></tr>'}</tbody></table></div>
    </div>
    <div class="card">
      <div class="card-title">自动处置记录 <span class="sub">命中 → 执行 → 校验 → 成功留证 / 失败转工单</span></div>
      <div class="table-wrap"><table><thead><tr>
        <th>时间</th><th>终端</th><th>命中规则</th><th>触发值</th><th>动作</th><th>状态</th><th>执行结果</th><th>操作</th>
      </tr></thead><tbody>${taskRows || '<tr><td colspan="8" class="empty">暂无自愈任务，等待终端上报真实健康指标触发</td></tr>'}</tbody></table></div>
    </div>
  </div>`;
}

function renderOverview() {
  const s = state.data.stats || {};
  const alerts = (state.data.alerts || []).slice(0, 6);
  const cats = {};
  (state.data.events || []).forEach(e => cats[e.category] = (cats[e.category] || 0) + 1);
  const maxCat = Math.max(1, ...Object.values(cats));
  const bars = Object.entries(cats).sort((a,b) => b[1]-a[1]).map(([k,v]) => `
    <div class="bar-row"><span class="bl">${esc(k)}</span><div class="bar-track"><div class="bar-fill" style="width:${Math.round(v/maxCat*100)}%"></div></div><span class="bv">${v} 次</span></div>`).join("");
  const kpi = (label, val, cls, foot) => `<div class="kpi-card"><div class="kpi-label">${label}</div><div class="kpi-val ${cls || ""}">${val}</div><div class="kpi-foot">${foot}</div></div>`;
  return `${pageHead("审计概览", "终端安全态势总览")}
    <div class="page-body">
      <div class="kpi-grid">
        ${kpi("在线终端", `${s.online_terminals} / ${s.total_terminals}`, "green", `离线 ${s.offline_terminals} 台`)}
        ${kpi("待处理告警", s.pending_alerts, "red", `高危 ${s.high_alerts} 条`)}
        ${kpi("待审批外发", s.pending_approvals, "accent", "需人工复核")}
        ${kpi("今日行为事件", s.events_today, "", "全量终端采集")}
        ${kpi("外发行为", s.external_events, "", "含微信/邮件/网盘")}
        ${kpi("未关闭工单", s.open_tickets, "", "IT 运维协同")}
      </div>
      <div class="panel-grid">
        <div class="card"><div class="card-title">行为事件分布 <span class="sub">按类别统计</span></div>${bars || '<div class="empty">暂无真实事件，等待员工端上报</div>'}</div>
        <div class="card"><div class="card-title">最新告警 <span class="sub">实时流</span></div>
          ${alerts.map(a => `<div class="feed-item"><span class="time">${fmtTime(a.created_at).slice(6,16)}</span>
            <span class="txt">${levelTag(a.level)} ${esc(a.title)}</span></div>`).join("") || '<div class="empty">暂无告警</div>'}
        </div>
      </div>
    </div>`;
}

function levelTag(level) {
  const cls = level === "高危" ? "high" : level === "中危" ? "mid" : level === "低危" ? "low" : "ok";
  return `<span class="tag ${cls}">${esc(level || "正常")}</span>`;
}

/* ================= AI 智能审计 ================= */
function renderAI() {
  const items = state.data.ai_findings || [];
  return `${pageHead("AI 智能审计", "基于终端行为基线的风险研判", '<button class="btn primary" data-action="ai-analyze">重新分析</button>')}
    <div class="page-body"><div class="findings">
      ${items.map(f => `<div class="finding-card ${f.level === "高危" ? "high" : "mid"}">
        <div class="finding-title"><span>${esc(f.title)}</span>${levelTag(f.level)}</div>
        <div class="finding-desc">${esc(f.summary)}</div>
        <div class="finding-meta">
          <span>终端：${esc(f.terminal_id)}</span>
          <span>置信度</span><div class="conf-bar"><div class="conf-fill" style="width:${Math.round(f.confidence*100)}%"></div></div>
          <span>${Math.round(f.confidence*100)}%</span>
          <span style="margin-left:auto">${fmtTime(f.created_at)}</span>
        </div></div>`).join("") || '<div class="empty">暂无研判结果</div>'}
    </div></div>`;
}

/* ================= 附件大量统计 ================= */
function renderAttachStat() {
  const evs = (state.data.events || []).filter(e => (e.target || "").match(/\.(xlsx|xls|pdf|zip|docx|doc|fig|rar|pptx|csv|7z|exe|msi)/i));
  const byTerm = {};
  evs.forEach(e => byTerm[e.terminal_id] = (byTerm[e.terminal_id] || 0) + 1);
  const max = Math.max(1, ...Object.values(byTerm));
  const bars = Object.entries(byTerm).sort((a,b)=>b[1]-a[1]).map(([k,v]) => `
    <div class="bar-row"><span class="bl" title="${esc(k)}">${esc(k)}</span>
      <div class="bar-track"><div class="bar-fill" style="width:${Math.round(v/max*100)}%"></div></div>
      <span class="bv">${v} 个</span></div>`).join("");
  return `${pageHead("附件大量统计", "敏感附件与外发文件体量分析")}
    <div class="page-body"><div class="panel-grid">
      <div class="card"><div class="card-title">终端附件外发排行 <span class="sub">文件数</span></div>${bars || '<div class="empty">暂无数据</div>'}</div>
      <div class="card"><div class="card-title">近期重点附件</div>
        ${evs.map(e => `<div class="feed-item"><span class="time">${fmtTime(e.created_at).slice(5,16)}</span>
          <span class="txt">${esc(e.target)} ${levelTag(e.risk)}<br><span style="color:var(--dim)">${esc(e.terminal_id)} · ${esc(e.action)}</span></span></div>`).join("")}
      </div></div></div>`;
}

/* ================= 软件分发 ================= */
function swStatusClass(s) {
  if (String(s).includes("成功")) return "ok";
  if (String(s).includes("失败")) return "high";
  if (String(s).includes("下载") || String(s).includes("安装中")) return "mid";
  if (String(s).includes("离线")) return "muted";
  return "low";
}

function renderSoftware() {
  const sw = state.data.software || [];
  const disp = state.data.dispatches || [];
  const terms = state.data.terminals || [];
  const realTerms = terms;
  const online = realTerms.filter(t => t.status === "online").length;
  const okCount = disp.filter(x => String(x.status).includes("成功")).length;
  return `${pageHead("软件分发", "自定义软件包上传与员工端自动安装",
    `<button class="btn" data-action="modal" data-modal="upload-sw">${icon("plus")}上传自定义软件</button>
     <button class="btn primary" data-action="modal" data-modal="dispatch">${icon("package")}新建分发</button>`)}
    <div class="page-body">
      <div class="kpi-grid" style="grid-template-columns:repeat(3,1fr);margin-bottom:12px">
        <div class="kpi-card"><div class="kpi-label">仓库软件包</div><div class="kpi-val accent">${sw.length}</div><div class="kpi-foot">支持 exe / msi / zip / bat / ps1</div></div>
        <div class="kpi-card"><div class="kpi-label">可下发终端</div><div class="kpi-val">${online}<span style="font-size:13px;color:var(--muted)"> / ${realTerms.length}</span></div><div class="kpi-foot">在线 / 已装 Agent 终端</div></div>
        <div class="kpi-card"><div class="kpi-label">安装成功</div><div class="kpi-val">${okCount}<span style="font-size:13px;color:var(--muted)"> / ${disp.length}</span></div><div class="kpi-foot">累计分发任务</div></div>
      </div>
      <div class="split-2">
        <div class="card"><div class="card-title">软件仓库 <span class="sub">${sw.length} 个包</span></div>
          ${sw.length ? `<div class="table-wrap"><table><thead><tr><th>软件名称</th><th>版本</th><th>大小</th><th>安装参数</th><th>操作</th></tr></thead><tbody>
          ${sw.map(x => `<tr>
            <td><div style="font-weight:600">${esc(x.name)}</div><div class="sw-desc">${esc(x.description || x.category || "自定义上传")}</div></td>
            <td class="mono">${esc(x.version || "-")}</td>
            <td>${esc(x.size || "-")}</td>
            <td class="mono sw-args" title="${esc(x.install_args || "按扩展名自动静默安装")}">${esc(x.install_args || "自动")}</td>
            <td style="white-space:nowrap"><button class="btn sm primary" data-action="dispatch-sw" data-id="${x.id}">分发</button>
              <button class="btn sm danger" data-action="del-sw" data-id="${x.id}">删除</button></td></tr>`).join("")}
          </tbody></table></div>` : `<div class="empty-hint">${icon("package")}<div>仓库为空，点击「上传自定义软件」添加安装包</div><div class="sw-desc">下发后员工端会自动下载并静默安装，无需人工干预</div></div>`}
        </div>
        <div class="card"><div class="card-title">分发任务 <span class="sub">${disp.length} 条</span></div>
          ${disp.length ? `<div class="table-wrap"><table><thead><tr><th>软件</th><th>目标终端</th><th>状态</th><th>结果</th><th>时间</th></tr></thead><tbody>
          ${disp.map(x => `<tr><td>${esc(x.software_name)}</td><td>${esc(x.terminal_id)}</td>
            <td><span class="tag ${swStatusClass(x.status)}">${esc(x.status)}</span></td>
            <td class="sw-result" title="${esc(x.result || "")}">${esc(x.result || "-")}</td>
            <td>${fmtTime(x.created_at)}</td></tr>`).join("")}
          </tbody></table></div>` : `<div class="empty-hint">${icon("check")}<div>暂无分发任务</div><div class="sw-desc">选择仓库中的软件，勾选目标终端即可下发自动安装</div></div>`}
        </div>
      </div>
    </div>`;
}

/* ================= 授权管理 ================= */
function renderLicense() {
  const st = state.data.settings || {};
  const used = Number(state.data.stats?.total_terminals || 0);
  const quota = Number(st.license_quota || 200);
  const expire = st.license_expire || "不限（自建部署）";
  const expired = !!st.license_expire && st.license_expire < new Date().toISOString().slice(0, 10);
  const over = quota > 0 && used > quota;
  const mods = [
    ["实时屏幕与远程协助", "已启用", (state.data.commands || []).filter(c => c.type === "live_start" || c.type === "remote_start").length + " 次会话"],
    ["行为日志与告警联动", "已启用", (state.data.events || []).length + " 条真实事件"],
    ["AI 智能行为分析", "已启用", (state.data.ai_findings || []).length + " 条研判"],
    ["软件分发与自动安装", "已启用", (state.data.software || []).length + " 个软件包 / " + (state.data.dispatches || []).length + " 次分发"],
    ["账号与终端台账", "已启用", (state.data.users || []).length + " 个账号 / " + used + " 台终端"],
  ];
  return `${pageHead("授权管理", "自建部署许可与模块状态", '<button class="btn primary" data-action="modal" data-modal="license">编辑授权信息</button>')}
    <div class="page-body"><div class="kpi-grid" style="grid-template-columns:repeat(3,1fr)">
      <div class="kpi-card"><div class="kpi-label">授权终端配额</div><div class="kpi-val ${over ? "red" : "accent"}">${quota || "不限"}</div><div class="kpi-foot">已接入 ${used} 台${over ? " · 超出配额" : ""}</div></div>
      <div class="kpi-card"><div class="kpi-label">授权有效期</div><div class="kpi-val ${expired ? "red" : "green"}" style="font-size:20px">${esc(expire)}</div><div class="kpi-foot">${expired ? "已过期，请更新" : "自建部署 · 无在线校验依赖"}</div></div>
      <div class="kpi-card"><div class="kpi-label">License 标识</div><div class="kpi-val mono" style="font-size:14px">${esc(st.license_key || "-")}</div><div class="kpi-foot">${esc(st.license_note || "按实际部署启用")}</div></div>
    </div>
    <div class="card"><div class="card-title">功能模块启用情况 <span class="sub">与真实数据联动</span></div><div class="table-wrap"><table>
      <thead><tr><th>模块名称</th><th>状态</th><th>真实运行数据</th></tr></thead><tbody>
      ${mods.map(m => `<tr><td>${m[0]}</td><td><span class="tag ok">${m[1]}</span></td><td>${esc(m[2])}</td></tr>`).join("")}
    </tbody></table></div></div></div>`;
}

/* ================= 通用表格页 ================= */
const PAGES = {
  logs: {
    title:"行为日志", sub:"终端全量行为采集", source:"events",
    filters:[{key:"category", dynamic:"categories"},
             {key:"risk", options:["全部","高危","中危","低危","正常"]}],
    search:true,
    columns:[
      {k:"created_at", t:"时间", w:"140px", f:v=>fmtTime(v)},
      {k:"terminal_id", t:"终端"},
      {k:"user", t:"用户"},
      {k:"category", t:"类别", f:v=>`<span class="tag muted">${esc(v)}</span>`},
      {k:"action", t:"行为"},
      {k:"target", t:"对象", f:v=>`<span class="ellip" title="${esc(v)}">${esc(v)}</span>`},
      {k:"risk", t:"风险", f:v=>levelTag(v)},
      {k:"detail", t:"说明", f:v=>`<span class="ellip" title="${esc(v)}">${esc(v || "-")}</span>`},
    ],
  },
  alerts: {
    title:"告警中心", sub:"风险告警处置", source:"alerts",
    filters:[{key:"level", options:["全部","高危","中危","低危"]},
             {key:"status", options:["全部","待处理","已处理","已忽略"]}],
    search:true,
    columns:[
      {k:"created_at", t:"时间", f:v=>fmtTime(v)},
      {k:"level", t:"级别", f:v=>levelTag(v)},
      {k:"title", t:"告警内容", f:v=>`<span class="ellip" style="max-width:340px">${esc(v)}</span>`},
      {k:"terminal_id", t:"终端"},
      {k:"category", t:"分类"},
      {k:"status", t:"状态", f:v=>`<span class="tag ${v==="待处理"?"high":"ok"}">${esc(v)}</span>`},
      {k:"_op", t:"操作", f:(v,r)=>r.status==="待处理"
        ? `<div class="row-actions"><button class="btn sm primary" data-action="alert-ticket" data-id="${r.id}">转工单</button><button class="btn sm" data-action="alert-done" data-id="${r.id}">标记处理</button><button class="btn sm ghost" data-action="alert-ignore" data-id="${r.id}">忽略</button></div>`
        : `<span style="color:var(--dim)">已归档</span>`},
    ],
  },
  aiusage: {
    title:"AI 使用审计", sub:"大模型对话与敏感输入检测", source:"events", fixed:{category:"AI 使用"},
    filters:[{key:"risk", options:["全部","高危","中危","低危","正常"]}], search:true,
    columns:[
      {k:"created_at", t:"时间", f:v=>fmtTime(v)},
      {k:"terminal_id", t:"终端"},
      {k:"user", t:"用户"},
      {k:"target", t:"模型 / 场景", f:v=>`<span class="ellip" style="max-width:300px">${esc(v)}</span>`},
      {k:"risk", t:"风险", f:v=>levelTag(v)},
      {k:"detail", t:"检测结果", f:v=>esc(v || "-")},
    ],
  },
  terminals: {
    title:"终端管理", sub:"资产台账与状态监控", source:"terminals", search:true,
    filters:[{key:"status", options:["全部","online","offline"]}],
    actions:'<button class="btn primary" data-action="modal" data-modal="addterm">添加终端</button>',
    columns:[
      {k:"name", t:"终端名称", f:(v,r)=>`<span class="link" data-action="goto-screen" data-id="${esc(r.id)}">${esc(v)}</span>`},
      {k:"id", t:"终端标识", f:v=>`<span class="mono">${esc(v)}</span>`},
      {k:"ip", t:"IP地址"},
      {k:"login_user", t:"登录用户"},
      {k:"os", t:"操作系统"},
      {k:"status", t:"状态", f:v=>`<span class="status-dot ${v==="online"?"ok":"off"}" style="margin-right:5px"></span>${v==="online"?"在线":"离线"}`},
      {k:"last_seen", t:"最后上线", f:v=>fmtTime(v)},
      {k:"_op", t:"操作", f:(v,r)=>`<div class="row-actions">
        <button class="btn sm" data-action="goto-screen" data-id="${esc(r.id)}">实时屏幕</button>
        <button class="btn sm" data-action="rename-term" data-id="${esc(r.id)}">重命名</button>
        <button class="btn sm danger" data-action="del-term" data-id="${esc(r.id)}">删除</button></div>`},
    ],
  },
  users: {
    title:"账号管理", sub:"控制台用户与角色", source:"users", search:true,
    filters:[{key:"status", options:["全部","启用","停用"]}],
    columns:[
      {k:"username", t:"账号", f:v=>`<span class="mono">${esc(v)}</span>`},
      {k:"display_name", t:"姓名"},
      {k:"role", t:"角色", f:v=>`<span class="tag ${v==="超级管理员"?"accent":"muted"}">${esc(v)}</span>`},
      {k:"department", t:"部门"},
      {k:"last_login", t:"最近登录", f:v=>fmtTime(v)},
      {k:"status", t:"状态", f:v=>`<span class="tag ${v==="启用"?"ok":"muted"}">${esc(v)}</span>`},
      {k:"_op", t:"操作", f:(v,r)=>`<button class="btn sm" data-action="toggle-user" data-id="${r.id}" data-status="${r.status}">${r.status==="启用"?"停用":"启用"}</button>`},
    ],
  },
  approvals: {
    title:"外发审批", sub:"敏感文件外发人工复核", source:"approvals", search:true,
    actions:'<button class="btn primary" data-action="modal" data-modal="approval">新建外发申请</button>',
    filters:[{key:"status", options:["全部","待审批","已通过","已拒绝"]}],
    columns:[
      {k:"created_at", t:"申请时间", f:v=>fmtTime(v)},
      {k:"applicant", t:"申请人"},
      {k:"terminal_id", t:"终端"},
      {k:"type", t:"类型"},
      {k:"target", t:"外发对象", f:v=>`<span class="ellip" style="max-width:280px">${esc(v)}</span>`},
      {k:"reason", t:"事由", f:v=>`<span class="ellip" style="max-width:200px">${esc(v)}</span>`},
      {k:"status", t:"状态", f:v=>`<span class="tag ${v==="待审批"?"mid":v==="已通过"?"ok":"high"}">${esc(v)}</span>`},
      {k:"_op", t:"操作", f:(v,r)=>r.status==="待审批"
        ? `<div class="row-actions"><button class="btn sm primary" data-action="approve" data-id="${r.id}" data-val="已通过">通过</button><button class="btn sm danger" data-action="approve" data-id="${r.id}" data-val="已拒绝">拒绝</button></div>`
        : `<span style="color:var(--dim)">已完成</span>`},
    ],
  },
  mailbox: {
    title:"外发邮件箱", sub:"发出邮件留存与检索", source:"events", categories:["邮件外发","邮件审计"], search:true,
    columns:[
      {k:"created_at", t:"时间", f:v=>fmtTime(v)}, {k:"terminal_id", t:"终端"}, {k:"user", t:"发件人"},
      {k:"action", t:"动作"}, {k:"target", t:"收件人 / 附件", f:v=>`<span class="ellip" style="max-width:320px">${esc(v)}</span>`},
      {k:"risk", t:"风险", f:v=>levelTag(v)}, {k:"detail", t:"摘要", f:v=>esc(v || "-")},
    ],
  },
  mailaudit: {
    title:"邮件审计", sub:"邮件正文与附件合规检查", source:"events",
    categories:["邮件外发","邮件审计","外发审批"],
    filters:[{key:"category", options:["全部","邮件外发","邮件审计","外发审批"]}], search:true,
    columns:[
      {k:"created_at", t:"时间", f:v=>fmtTime(v)}, {k:"terminal_id", t:"终端"}, {k:"user", t:"用户"},
      {k:"category", t:"类型", f:v=>`<span class="tag muted">${esc(v)}</span>`},
      {k:"target", t:"邮件 / 附件", f:v=>`<span class="ellip" style="max-width:300px">${esc(v)}</span>`},
      {k:"risk", t:"风险", f:v=>levelTag(v)}, {k:"detail", t:"命中规则", f:v=>esc(v || "-")},
    ],
  },
  transfer: {
    title:"文件传输追踪", sub:"IM / 网盘 / 外设 / 外联传输链路", source:"events",
    categories:["文件传输","文件外发","USB 设备","网络访问"], search:true,
    columns:[
      {k:"created_at", t:"时间", f:v=>fmtTime(v)}, {k:"terminal_id", t:"终端"}, {k:"user", t:"用户"},
      {k:"action", t:"通道"}, {k:"target", t:"文件", f:v=>`<span class="ellip" style="max-width:280px">${esc(v)}</span>`},
      {k:"risk", t:"风险", f:v=>levelTag(v)}, {k:"detail", t:"追踪说明", f:v=>esc(v || "-")},
    ],
  },
  forensics: {
    title:"应用文件取证", sub:"截屏与关键文件留证（含 SHA256）", source:"events",
    categories:["应用取证"], search:true,
    columns:[
      {k:"created_at", t:"取证时间", f:v=>fmtTime(v)}, {k:"terminal_id", t:"终端"},
      {k:"action", t:"来源应用"}, {k:"target", t:"文件 / 路径", f:v=>`<span class="ellip" style="max-width:320px">${esc(v)}</span>`},
      {k:"risk", t:"密级", f:v=>levelTag(v)}, {k:"detail", t:"哈希 / 说明", f:v=>`<span class="mono">${esc(v || "-")}</span>`},
    ],
  },
  print: {
    title:"打印监控", sub:"打印作业与页数审计", source:"events", fixed:{category:"打印监控"}, search:true,
    columns:[
      {k:"created_at", t:"时间", f:v=>fmtTime(v)}, {k:"terminal_id", t:"终端"}, {k:"user", t:"用户"},
      {k:"action", t:"动作"}, {k:"target", t:"打印机 / 文档", f:v=>`<span class="ellip" style="max-width:320px">${esc(v)}</span>`},
      {k:"risk", t:"风险", f:v=>levelTag(v)}, {k:"detail", t:"备注", f:v=>esc(v || "-")},
    ],
  },
  tickets: {
    title:"IT 工单", sub:"运维工单流转", source:"tickets", search:true,
    filters:[{key:"status", options:["全部","待处理","处理中","已完成"]}],
    actions:'<button class="btn primary" data-action="modal" data-modal="ticket">新建工单</button>',
    columns:[
      {k:"id", t:"编号", f:v=>"#" + String(v).padStart(4,"0")},
      {k:"title", t:"标题"}, {k:"applicant", t:"申请人"}, {k:"terminal_id", t:"终端"},
      {k:"priority", t:"优先级", f:v=>`<span class="tag ${v==="高"?"high":v==="中"?"mid":"low"}">${esc(v)}</span>`},
      {k:"status", t:"状态", f:v=>`<span class="tag ${v==="已完成"?"ok":"mid"}">${esc(v)}</span>`},
      {k:"created_at", t:"创建时间", f:v=>fmtTime(v)},
      {k:"_op", t:"操作", f:(v,r)=>r.status!=="已完成"?`<button class="btn sm" data-action="ticket-done" data-id="${r.id}">办结</button>`:`<span style="color:var(--dim)">已办结</span>`},
    ],
  },
  shares: {
    title:"共享申请", sub:"共享目录权限审批", source:"shares", search:true,
    actions:'<button class="btn primary" data-action="modal" data-modal="share">新建共享申请</button>',
    filters:[{key:"status", options:["全部","待审批","已通过","已拒绝"]}],
    columns:[
      {k:"created_at", t:"申请时间", f:v=>fmtTime(v)}, {k:"applicant", t:"申请人"},
      {k:"folder", t:"目录路径", f:v=>`<span class="mono">${esc(v)}</span>`},
      {k:"terminal_id", t:"终端"}, {k:"permission", t:"权限"},
      {k:"status", t:"状态", f:v=>`<span class="tag ${v==="待审批"?"mid":v==="已通过"?"ok":"high"}">${esc(v)}</span>`},
      {k:"_op", t:"操作", f:(v,r)=>r.status==="待审批"
        ? `<div class="row-actions"><button class="btn sm primary" data-action="share-decide" data-id="${r.id}" data-val="已通过">通过</button><button class="btn sm danger" data-action="share-decide" data-id="${r.id}" data-val="已拒绝">拒绝</button></div>`
        : `<span style="color:var(--dim)">已完成</span>`},
    ],
  },
};

function renderTablePage(cfg) {
  if (!cfg) return `${pageHead("未找到页面")}<div class="page-body"><div class="empty">页面不存在</div></div>`;
  let rows = (state.data[cfg.source] || []).slice();
  if (cfg.fixed) Object.entries(cfg.fixed).forEach(([k,v]) => rows = rows.filter(r => r[k] === v));
  if (cfg.categories) rows = rows.filter(r => cfg.categories.includes(r.category));
  const flt = state.filters[state.activeNav] || {};
  (cfg.filters || []).forEach(f => {
    if (flt[f.key] && flt[f.key] !== "全部") rows = rows.filter(r => String(r[f.key]) === flt[f.key]);
  });
  if (state.search) {
    const q = state.search.toLowerCase();
    rows = rows.filter(r => Object.values(r).some(v => String(v ?? "").toLowerCase().includes(q)));
  }
  const catOptions = ["全部", ...Array.from(new Set((state.data.events || []).map(e => e.category).filter(Boolean)))];
  const filtersHtml = (cfg.filters || []).map(f => {
    const opts = f.dynamic === "categories" ? catOptions : (f.options || ["全部"]);
    return `<select data-filter="${f.key}">
      ${opts.map(o => `<option value="${o}" ${(flt[f.key]||"全部")===o?"selected":""}>${o==="online"?"在线":o==="offline"?"离线":o}</option>`).join("")}
    </select>`;
  }).join("");
  const searchHtml = cfg.search ? `<input type="text" style="width:200px" placeholder="搜索关键字..." value="${esc(state.search)}" data-search="1">` : "";
  const cols = cfg.columns.map(c => `<th style="${c.w?`width:${c.w}`:""}">${c.t}</th>`).join("");
  const body = rows.length ? rows.map(r => "<tr>" + cfg.columns.map(c =>
    `<td>${c.f ? c.f(r[c.k], r) : esc(r[c.k] ?? "-")}</td>`).join("") + "</tr>").join("")
    : `<tr><td colspan="${cfg.columns.length}"><div class="empty">暂无真实数据 · 员工端上线后自动采集，或由管理员操作生成</div></td></tr>`;
  return `${pageHead(cfg.title, cfg.sub, cfg.actions || "")}
    <div class="page-body">
      <div class="filter-bar">${filtersHtml}${searchHtml}<span class="spacer"></span>
        <span style="color:var(--muted)">共 ${rows.length} 条</span></div>
      <div class="table-wrap"><table><thead><tr>${cols}</tr></thead><tbody>${body}</tbody></table></div>
    </div>`;
}

/* ================= 弹窗 ================= */
function closeModal() { $("#modal-root").innerHTML = ""; }
function showModal(title, body, foot, wide = false) {
  $("#modal-root").innerHTML = `<div class="modal-mask" data-action="close-mask">
    <div class="modal-box ${wide?"wide":""}" data-stop="1">
      <div class="modal-head"><span>${title}</span><button class="modal-close" data-action="close-modal">×</button></div>
      <div class="modal-body">${body}</div>
      <div class="modal-foot">${foot || '<button class="btn" data-action="close-modal">关闭</button>'}</div>
    </div></div>`;
}

function openFullscreen() {
  const sel = selectedTerminal();
  const shots = sel ? (state.data.screenshots || []).filter(s => s.terminal_id === sel.id) : [];
  const shot = shots[state.activeScreen] || shots[0];
  const isLive = !!(state.liveId && sel && state.liveId === sel.id);
  if (!shot && !isLive) { toast("当前终端暂无画面"); return; }
  const liveIdx = state.activeScreen || 0;
  const src = isLive
    ? (_livePoll.urls[liveIdx] || BLANK_PIXEL)
    : `/media/${encodeURIComponent(shot.file_path)}?t=${encodeURIComponent(shot.captured_at)}`;
  showModal(`${isLive ? "实时监控" : "实时画面"} - ${isLive ? "屏幕 " + (liveIdx + 1) : shot.label}`,
    `<div style="position:relative;min-height:180px;background:#0b0b0e;border-radius:3px">
       <img src="${src}" style="width:100%;display:block;border-radius:3px" ${isLive ? `id="modal-live-img" data-live-idx="${liveIdx}"` : ""}>
       ${isLive ? `<div class="live-wait" id="modal-live-wait" style="position:absolute;inset:0;${_livePoll.urls[liveIdx] ? "display:none" : ""}">${icon("screen")}<div class="live-wait-msg">正在等待终端回传实时画面…</div><div class="live-wait-sub">若终端离线或员工端版本过旧，请重新安装最新员工端安装包</div></div>` : ""}
     </div>`,
    '<button class="btn" data-action="close-modal">关闭</button>', true);
}

function openModal(kind, source = null) {
  const sel = selectedTerminal();
  const el = source;
  if (kind === "popup") {
    showModal("弹出提示 - " + (sel?.name || ""), `
      <div class="form-row"><label>提示内容（将下发至终端桌面）</label>
      <textarea id="popup-msg" rows="3" placeholder="例如：请于 18:00 前完成敏感文件外发审批">请输入提示内容</textarea></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="send-popup">发送提示</button>`);
  } else if (kind === "processes") {
    const last = (state.data.commands || []).find(c => c.terminal_id === sel?.id && c.type === "processes" && c.result);
    let procs = [];
    if (last) { try { procs = JSON.parse(last.result); } catch (e) {} }
    showModal("结束进程 - " + (sel?.name || ""), `
      <div style="color:var(--muted);margin-bottom:10px">进程列表来自员工端实时上报，不含任何预设数据：</div>
      ${procs.length ? `<div class="table-wrap" style="max-height:360px;overflow:auto"><table><thead><tr><th>PID</th><th>进程名</th><th>操作</th></tr></thead><tbody>
      ${procs.map(p => `<tr><td class="mono">${p.pid}</td><td>${esc(p.name)}</td>
        <td><button class="btn sm danger" data-action="kill-pid" data-pid="${p.pid}" data-name="${esc(p.name)}">结束</button></td></tr>`).join("")}
      </tbody></table></div>` : `<div class="empty">尚未获取该终端的真实进程列表</div>`}`,
      `<button class="btn" data-action="close-modal">关闭</button><button class="btn primary" data-action="refresh-processes">向终端获取进程列表</button>`, true);
  } else if (kind === "face") {
    showModal("高权限身份复核", `
      <div style="color:var(--text2);margin-bottom:10px">执行锁屏、结束进程、远程桌面等高权限操作前，需要验证管理员密码（5 分钟内免重复验证）。</div>
      <div class="form-row"><label>管理员密码</label><input type="password" id="face-pass" placeholder="请输入控制台登录密码"></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="verify-identity" data-cmd="${esc(el?.dataset?.cmd || "")}" data-task-id="${esc(el?.dataset?.taskId || "")}">验证并继续</button>`);
  } else if (kind === "license") {
    const st = state.data.settings || {};
    showModal("编辑授权信息", `
      <div class="form-row"><label>授权终端配额</label><input type="text" id="lic-quota" value="${esc(st.license_quota || "200")}"></div>
      <div class="form-row"><label>授权到期日（YYYY-MM-DD，留空为不限）</label><input type="text" id="lic-expire" value="${esc(st.license_expire || "")}" placeholder="2027-12-31"></div>
      <div class="form-row"><label>License 标识</label><input type="text" id="lic-key" value="${esc(st.license_key || "")}"></div>
      <div class="form-row"><label>备注</label><input type="text" id="lic-note" value="${esc(st.license_note || "")}"></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="save-license">保存</button>`);
  } else if (kind === "approval") {
    showModal("新建外发申请", `
      <div class="form-row"><label>申请人</label><input type="text" id="ap-user" value="${esc(selectedTerminal()?.login_user || "admin")}"></div>
      <div class="form-row"><label>关联终端</label><select id="ap-term">${(state.data.terminals || []).map(t => `<option value="${esc(t.id)}" ${t.id === selectedTerminal()?.id ? "selected" : ""}>${esc(t.name)} (${esc(t.id)})</option>`).join("")}</select></div>
      <div class="form-row"><label>申请类型</label><select id="ap-type"><option>文件外发</option><option>外发邮件</option><option>USB 使用</option><option>软件安装</option></select></div>
      <div class="form-row"><label>外发对象</label><input type="text" id="ap-target" placeholder="文件名 / 收件人 / 设备"></div>
      <div class="form-row"><label>申请事由</label><input type="text" id="ap-reason" placeholder="业务说明"></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-approval">提交申请</button>`);
  } else if (kind === "share") {
    showModal("新建共享申请", `
      <div class="form-row"><label>申请人</label><input type="text" id="sh-user" value="${esc(selectedTerminal()?.login_user || "admin")}"></div>
      <div class="form-row"><label>关联终端</label><select id="sh-term">${(state.data.terminals || []).map(t => `<option value="${esc(t.id)}" ${t.id === selectedTerminal()?.id ? "selected" : ""}>${esc(t.name)} (${esc(t.id)})</option>`).join("")}</select></div>
      <div class="form-row"><label>共享目录</label><input type="text" id="sh-folder" placeholder="\\\\server\\dept\\folder"></div>
      <div class="form-row"><label>权限</label><select id="sh-perm"><option>只读</option><option>读写</option></select></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-share">提交申请</button>`);
  } else if (kind === "upload-sw") {
    showModal("上传自定义软件", `
      <div class="form-row"><label>软件名称 *</label><input type="text" id="sw-name" placeholder="如 企业微信 4.1.26"></div>
      <div class="form-row" style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
        <div><label>版本号</label><input type="text" id="sw-ver" placeholder="如 1.0.0"></div>
        <div><label>分类</label><select id="sw-cat"><option>办公协同</option><option>开发工具</option><option>安全软件</option><option>网络访问</option><option>运维工具</option><option>自定义软件</option></select></div>
      </div>
      <div class="form-row"><label>安装包文件 *（最大 512MB）</label>
        <input type="file" id="sw-file" accept=".exe,.msi,.zip,.7z,.bat,.cmd,.ps1,.msix,.appx,.jar"></div>
      <div class="form-row"><label>静默安装参数（留空自动）</label>
        <input type="text" id="sw-args" placeholder="如 /S、/qn /norestart、--silent"></div>
      <div class="form-row"><label>软件说明</label><input type="text" id="sw-desc" placeholder="可选，便于识别用途"></div>
      <div class="form-note">支持 exe / msi / zip / bat / cmd / ps1。留空时默认：exe 加 /S，msi 用 msiexec /qn /norestart，zip 解压后自动运行 setup.exe；参数需与安装包本身支持的静默开关一致。</div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-sw-upload">上传入库</button>`);
  } else if (kind === "dispatch") {
    const sw = (state.data.software || []);
    const realTerms = state.data.terminals || [];
    const preset = el?.dataset?.id || "";
    showModal("新建软件分发", `
      <div class="form-row"><label>选择软件包</label>
        <select id="disp-sw">${sw.map(s => `<option value="${s.id}" ${String(s.id) === String(preset) ? "selected" : ""}>${esc(s.name)} ${esc(s.version || "")} (${esc(s.size || "")})</option>`).join("") || '<option value="">暂无软件包</option>'}</select></div>
      <div class="form-row"><label>目标终端（可多选）</label>
        <div class="sw-term-list">${realTerms.map(t => `<label class="sw-term-item"><input type="checkbox" name="disp-term" value="${esc(t.id)}" ${t.status === "online" ? "checked" : ""}>
          <span>${esc(t.name || t.id)}</span><span class="mono sw-term-id">${esc(t.id)}</span>
          <span class="tag ${t.status === "online" ? "ok" : "muted"}">${t.status === "online" ? "在线" : "离线"}</span></label>`).join("") || '<div class="form-note">暂无已安装 Agent 的真实终端，请先在「部署中心」下载员工端安装包给员工安装</div>'}</div></div>
      <div class="form-note">下发后员工端自动下载安装包并静默安装；离线终端会在上线后自动执行，安装结果同步到「软件分发」与「行为日志」。</div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-dispatch">下发并安装</button>`, true);
  } else if (kind === "rename") {
    const tid = el.dataset.id;
    const term = (state.data.terminals || []).find(t => t.id === tid);
    if (!term) { toast("未找到该终端"); return; }
    showModal("重命名终端", `
      <div class="form-row"><label>终端标识</label><input type="text" value="${esc(term.id)}" readonly></div>
      <div class="form-row"><label>显示名称</label><input type="text" id="rn-name" value="${esc(term.name || "")}" placeholder="如 张三-办公机"></div>
      <div class="form-note">修改后仅影响后台显示，员工电脑主机名不变；Agent 重启或重新上线也不会覆盖此名称。</div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-rename" data-id="${esc(tid)}">保存</button>`);
  } else if (kind === "addterm") {
    showModal("添加终端", `
      <div class="form-row"><label>终端标识（主机名 / ID）</label><input type="text" id="nt-id" placeholder="如 PC-TEST-001"></div>
      <div class="form-row"><label>显示名称</label><input type="text" id="nt-name" placeholder="如 测试终端"></div>
      <div class="form-row"><label>IP 地址</label><input type="text" id="nt-ip" placeholder="192.168.3.100"></div>
      <div class="form-row"><label>操作系统</label><select id="nt-os"><option>Windows 10</option><option>Windows 11</option><option>macOS 14.5</option></select></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-term">保存</button>`);
  } else if (kind === "ticket") {
    showModal("新建 IT 工单", `
      <div class="form-row"><label>工单标题</label><input type="text" id="tk-title" placeholder="请输入问题描述"></div>
      <div class="form-row"><label>申请人</label><input type="text" id="tk-user" value="admin"></div>
      <div class="form-row"><label>优先级</label><select id="tk-prio"><option>中</option><option>高</option><option>低</option></select></div>
      <div class="form-row"><label>详细描述</label><textarea id="tk-desc" rows="3"></textarea></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-ticket">提交工单</button>`);
  } else if (kind === "password") {
    showModal("修改管理员密码", `
      <div class="form-row"><label>原密码</label><input type="password" id="pw-old" placeholder="默认 admin123"></div>
      <div class="form-row"><label>新密码（至少 6 位）</label><input type="password" id="pw-new" placeholder="请输入新密码"></div>
      <div class="form-row"><label>确认新密码</label><input type="password" id="pw-new2" placeholder="再次输入"></div>`,
      `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="submit-password">保存密码</button>`);
  }
}

/* ================= 实时监控 ================= */
async function startLive() {
  const sel = selectedTerminal();
  if (!sel) { toast("请先选择终端"); return; }
  if (sel.status !== "online") { toast("该终端离线，无法开启实时监控"); return; }
  try {
    await api("/api/live/start", "POST", { terminal_id: sel.id, ...liveParams() });
    state.liveId = sel.id;
    state.liveSince = Date.now();
    _livePoll.lastOk = Date.now(); _livePoll.reconnectAt = 0;
    toast(`已开启实时监控（${state.liveFps} fps · ${(LIVE_QUALITY[state.liveQuality] || LIVE_QUALITY.hd).label}）`);
    render();
  } catch (e) { toast("开启失败：" + e.message); }
}

async function stopLive() {
  if (!state.liveId) return;
  const tid = state.liveId;
  state.liveId = "";
  stopLivePolling();
  try { await api("/api/live/stop", "POST", { terminal_id: tid }); } catch (e) {}
  render();
}

/* ================= 指令下发 ================= */
async function issueCommand(type, params = {}) {
  const sel = selectedTerminal();
  if (!sel) { toast("请先选择终端"); return; }
  try {
    await api("/api/commands", "POST", { terminal_id: sel.id, type, params, operator: "admin" });
    toast(`已下发指令：${CMD_LABELS[type] || type}`);
    await refreshData();
    render();
  } catch (e) { toast("下发失败：" + e.message); }
}

/* ================= 全局事件委托 ================= */
document.addEventListener("click", async (e) => {
  const mask = e.target.closest("[data-action='close-mask']");
  if (mask && !e.target.closest("[data-stop]")) { closeModal(); return; }
  const el = e.target.closest("[data-nav],[data-action]");
  if (!el) return;
  const action = el.dataset.action;

  if (el.dataset.nav) {
    if (state.remoteId && el.dataset.nav !== "realtime") await stopRemoteDesktop(true);
    state.activeNav = el.dataset.nav; state.filters = {}; state.search = "";
    render(); return;
  }
  if (!action) return;

  switch (action) {
    case "close-modal": closeModal(); return;
    case "download-employee-zip": {
      toast("正在生成员工端安装包...");
      try {
        const res = await fetch("/api/deploy/employee-zip", { credentials: "same-origin" });
        if (!res.ok) throw new Error("服务返回 " + res.status);
        const blob = await res.blob();
        const url = URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url; a.download = "终端审计Agent_员工安装包.zip";
        document.body.appendChild(a); a.click(); a.remove();
        setTimeout(() => URL.revokeObjectURL(url), 5000);
        toast("员工端安装包已下载");
      } catch (err) { toast("生成失败：" + err.message); }
      return;
    }
    case "copy-deploy-addr": {
      const addr = state.deployInfo?.address || (location.host ? "http://" + location.host : "");
      try { await navigator.clipboard.writeText(addr); toast("已复制：" + addr); }
      catch (e) { toast("后台地址：" + addr); }
      return;
    }
    case "submit-password": {
      const oldp = $("#pw-old")?.value || "", p1 = $("#pw-new")?.value || "", p2 = $("#pw-new2")?.value || "";
      if (p1 !== p2) { toast("两次输入的新密码不一致"); return; }
      try {
        await api("/api/password", "POST", { old_password: oldp, new_password: p1 });
        closeModal(); toast("密码已修改，下次登录请使用新密码");
      } catch (err) { toast(err.message); }
      return;
    }
    case "logout":
      if (state.remoteId) await stopRemoteDesktop(true);
      try { await api("/api/logout"); } catch (e) {}
      showLogin(); return;
    case "select-term":
      if (state.remoteId && state.remoteId !== el.dataset.id) await stopRemoteDesktop(true);
      if (state.liveId && state.liveId !== el.dataset.id) await stopLive();
      state.selectedTerminalId = el.dataset.id; state.activeScreen = 0; render(); return;
    case "remote-stop":
      await stopRemoteDesktop(); return;
    case "remote-text":
      showModal("向远程桌面输入文字", `
        <div class="form-row"><label>文字将作为键盘输入发送到员工电脑（支持中文）</label>
        <textarea id="rt-text" rows="3" placeholder="请输入要输入的文字"></textarea></div>`,
        `<button class="btn" data-action="close-modal">取消</button><button class="btn primary" data-action="send-remote-text">发送输入</button>`);
      return;
    case "send-remote-text": {
      const txt = $("#rt-text")?.value || "";
      closeModal();
      if (txt && state.remoteId) {
        queueRemote({ type: "text", text: txt }, true);
        toast("已发送到远程桌面");
      }
      return;
    }
    case "live-toggle":
      if (state.liveId === selectedTerminal()?.id) await stopLive();
      else await startLive();
      return;
    case "live-fps": {
      state.liveFps = Number(el.value);
      if (state.liveId) await api("/api/live/start", "POST", { terminal_id: state.liveId, ...liveParams() });
      toast("实时画面帧率已设为 " + state.liveFps + " fps"); return;
    }
    case "live-quality": {
      state.liveQuality = el.value;
      if (state.liveId) await api("/api/live/start", "POST", { terminal_id: state.liveId, ...liveParams() });
      toast("画面清晰度已设为 " + (LIVE_QUALITY[state.liveQuality] || LIVE_QUALITY.hd).label); return;
    }
    case "screen-mode":
      state.screenMode = state.screenMode === "multi" ? "single" : "multi"; render(); return;
    case "auto-refresh":
      state.autoRefresh = !state.autoRefresh; toast(state.autoRefresh ? "已开启画面自动刷新" : "已关闭自动刷新"); render(); return;
    case "focus-screen":
      state.activeScreen = Number(el.dataset.idx);
      document.querySelectorAll(".screen-card").forEach(c => c.classList.toggle("active", Number(c.dataset.idx) === state.activeScreen));
      return;
    case "fullscreen": openFullscreen(); return;
    case "exit-remote":
      if (state.remoteId) await stopRemoteDesktop();
      else { await stopLive(); toast("已退出实时监控会话"); }
      return;
    case "modal": openModal(el.dataset.modal, el); return;
    case "cmd": {
      const t = el.dataset.type;
      const privileged = ["lock_screen", "kill_process", "remote_desktop"].includes(t);
      if (privileged && Date.now() - state.identityVerified > 300000) {
        openModal("face", { dataset: { cmd: t } });
        return;
      }
      if (t === "popup" || t === "processes") openModal(t);
      else if (t === "remote_desktop") await startRemoteDesktop();
      else if (t === "screen_refresh" || t === "screenshot") issueCommand("screenshot");
      else issueCommand(t);
      return;
    }
    case "refresh-processes": {
      closeModal();
      await issueCommand("processes");
      toast("进程列表已下发采集，请稍后点「结束进程」查看真实列表");
      return;
    }
    case "verify-identity": {
      const pw = $("#face-pass")?.value || "";
      const cmd = el.dataset.cmd || "";
      try {
        await api("/api/verify-password", "POST", { password: pw });
        state.identityVerified = Date.now();
        closeModal();
        toast("身份复核通过（5 分钟内有效）");
        if (cmd === "remote_desktop") await startRemoteDesktop();
        else if (cmd === "autoheal-confirm") {
          const r = await api("/api/autoheal/confirm", "POST", { task_id: Number(el.dataset.taskId) });
          toast("已确认并下发自愈指令 #" + r.command_id);
          await refreshData(); render();
        }
        else if (cmd) await issueCommand(cmd);
      } catch (err) { toast(err.message); }
      return;
    }
    case "save-license": {
      const pairs = {
        license_quota: $("#lic-quota")?.value.trim() || "200",
        license_expire: $("#lic-expire")?.value.trim() || "",
        license_key: $("#lic-key")?.value.trim() || "",
        license_note: $("#lic-note")?.value.trim() || "",
      };
      for (const [k, v] of Object.entries(pairs)) {
        await api("/api/bootstrap/settings", "POST", { key: k, value: v });
      }
      closeModal(); toast("授权信息已保存"); await refreshData(); render(); return;
    }
    case "submit-approval": {
      const target = ($("#ap-target")?.value || "").trim();
      if (!target) { toast("请填写外发对象"); return; }
      await api("/api/approvals", "POST", {
        applicant: ($("#ap-user")?.value || "admin").trim(),
        terminal_id: $("#ap-term")?.value || "-",
        type: $("#ap-type")?.value || "文件外发", target,
        reason: ($("#ap-reason")?.value || "").trim(), status: "待审批"
      });
      closeModal(); toast("外发申请已提交，已同步到行为日志"); await refreshData(); render(); return;
    }
    case "submit-share": {
      const folder = ($("#sh-folder")?.value || "").trim();
      if (!folder) { toast("请填写共享目录"); return; }
      await api("/api/shares", "POST", {
        applicant: ($("#sh-user")?.value || "admin").trim(),
        terminal_id: $("#sh-term")?.value || "-",
        folder, permission: $("#sh-perm")?.value || "只读", status: "待审批"
      });
      closeModal(); toast("共享申请已提交，已同步到行为日志"); await refreshData(); render(); return;
    }
    case "autoheal-scan": {
      const r = await api("/api/autoheal/scan", "POST", {});
      toast(`已向 ${r.dispatched} 台在线终端下发健康巡检${r.skipped ? `，跳过 ${r.skipped} 台旧版员工端` : ""}`);
      await new Promise(res => setTimeout(res, 1200));
      await refreshData(); render(); return;
    }
    case "scan-term": {
      await api("/api/commands", "POST", { terminal_id: el.dataset.id, type: "health_collect",
                                           params: {}, operator: "admin" });
      toast("已下发健康巡检，稍后自动刷新"); return;
    }
    case "toggle-rule": {
      const enabled = el.dataset.enabled === "1" ? 0 : 1;
      await api("/api/autoheal/rule", "POST", { id: Number(el.dataset.id), enabled });
      toast(enabled ? "规则已启用" : "规则已停用"); await refreshData(); render(); return;
    }
    case "edit-rule": {
      const r = (state.data.auto_rules || []).find(x => x.id === Number(el.dataset.id));
      if (!r) return;
      const opts = ["<", ">", "<=", ">=", "=="].map(o => `<option value="${o}" ${o === r.op ? "selected" : ""}>${o}</option>`).join("");
      const risks = ["低危", "中危", "高危"].map(o => `<option value="${o}" ${o === r.risk ? "selected" : ""}>${o}</option>`).join("");
      showModal("调整自愈规则 - " + r.name,
        `<div class="form-row"><label>触发阈值</label><input type="number" step="0.1" id="ah-thr" value="${r.threshold}"></div>
         <div class="form-row"><label>比较方式</label><select id="ah-op">${opts}</select></div>
         <div class="form-row"><label>风险级别</label><select id="ah-risk">${risks}</select></div>
         <div class="form-row"><label>冷却时间(分)</label><input type="number" id="ah-cd" value="${r.cooldown_min}"></div>
         <div class="form-row"><label>说明</label><div style="font-size:11px;color:var(--muted)">${esc(r.description || "")}</div></div>`,
        `<button class="btn" data-action="close-modal">取消</button>
         <button class="btn primary" data-action="save-rule" data-id="${r.id}">保存规则</button>`);
      return;
    }
    case "save-rule": {
      await api("/api/autoheal/rule", "POST", {
        id: Number(el.dataset.id), threshold: Number($("#ah-thr")?.value),
        op: $("#ah-op")?.value, risk: $("#ah-risk")?.value, cooldown_min: Number($("#ah-cd")?.value)
      });
      closeModal(); toast("自愈规则已更新"); await refreshData(); render(); return;
    }
    case "confirm-task": {
      const tid = el.dataset.id;
      if (Date.now() - state.identityVerified > 300000) {
        openModal("face", { dataset: { cmd: "autoheal-confirm", taskId: tid } });
        return;
      }
      const r = await api("/api/autoheal/confirm", "POST", { task_id: Number(tid) });
      toast("已确认并下发自愈指令 #" + r.command_id); await refreshData(); render(); return;
    }
    case "ignore-task": {
      await api("/api/autoheal/ignore", "POST", { task_id: Number(el.dataset.id) });
      toast("已忽略该高危处置任务"); await refreshData(); render(); return;
    }
    case "alert-ticket": {
      const r = await api("/api/alerts/ticket", "POST", { alert_id: Number(el.dataset.id) });
      toast("已转为工单 #" + r.ticket_id); await refreshData(); render(); return;
    }
    case "send-popup": {
      const msg = $("#popup-msg")?.value.trim() || "系统提示";
      closeModal(); await issueCommand("popup", { message: msg }); return;
    }
    case "kill-pid": {
      closeModal(); await issueCommand("kill_process", { pid: el.dataset.pid, name: el.dataset.name }); return;
    }
    case "goto-screen":
      if (state.remoteId && state.remoteId !== el.dataset.id) await stopRemoteDesktop(true);
      if (state.liveId && state.liveId !== el.dataset.id) await stopLive();
      state.selectedTerminalId = el.dataset.id; state.activeNav = "realtime"; render(); return;
    case "rename-term":
      openModal("rename", el); return;
    case "submit-rename": {
      const name = ($("#rn-name")?.value || "").trim();
      if (!name) { toast("请输入显示名称"); return; }
      await api("/api/terminals/" + encodeURIComponent(el.dataset.id), "PATCH",
                { name, custom_name: name });
      closeModal(); toast("终端名称已更新"); await refreshData(); render(); return;
    }
    case "del-term":
      if (!confirm("确认删除该终端？")) return;
      await api("/api/terminals/" + encodeURIComponent(el.dataset.id), "DELETE");
      toast("终端已删除"); await refreshData(); render(); return;
    case "alert-done":
    case "alert-ignore":
      await api("/api/alerts/" + el.dataset.id, "PATCH", { status: action === "alert-done" ? "已处理" : "已忽略" });
      toast("告警状态已更新"); await refreshData(); render(); return;
    case "approve":
      await api("/api/approvals/" + el.dataset.id, "PATCH", { status: el.dataset.val });
      toast("审批结果：" + el.dataset.val); await refreshData(); render(); return;
    case "share-decide":
      await api("/api/shares/" + el.dataset.id, "PATCH", { status: el.dataset.val });
      toast("共享申请：" + el.dataset.val); await refreshData(); render(); return;
    case "toggle-user":
      await api("/api/users/" + el.dataset.id, "PATCH", { status: el.dataset.status === "启用" ? "停用" : "启用" });
      toast("账号状态已更新"); await refreshData(); render(); return;
    case "ticket-done":
      await api("/api/tickets/" + el.dataset.id, "PATCH", { status: "已完成" });
      toast("工单已办结"); await refreshData(); render(); return;
    case "ai-analyze":
      await api("/api/ai/analyze", "POST", {});
      toast("AI 风险分析已完成"); await refreshData(); render(); return;
    case "submit-sw-upload": {
      const name = ($("#sw-name")?.value || "").trim();
      const file = $("#sw-file")?.files?.[0];
      if (!name) { toast("请填写软件名称"); return; }
      if (!file) { toast("请选择安装包文件"); return; }
      const fd = new FormData();
      fd.append("name", name);
      fd.append("version", ($("#sw-ver")?.value || "").trim());
      fd.append("category", $("#sw-cat")?.value || "自定义软件");
      fd.append("description", ($("#sw-desc")?.value || "").trim());
      fd.append("install_args", ($("#sw-args")?.value || "").trim());
      fd.append("file", file);
      toast("正在上传 " + file.name + " ...");
      try {
        const res = await fetch("/api/software/upload", { method: "POST", body: fd, credentials: "same-origin" });
        const data = await res.json().catch(() => ({}));
        if (res.status === 401) { showLogin(); return; }
        if (data.error) throw new Error(data.error);
        closeModal(); toast("「" + name + "」已入库，可直接分发安装");
        await refreshData(); render();
      } catch (err) { toast("上传失败：" + err.message); }
      return;
    }
    case "dispatch-sw":
      openModal("dispatch", el); return;
    case "del-sw":
      if (!confirm("确认从软件仓库删除该软件包及安装包文件？已创建的分发记录会保留。")) return;
      await api("/api/software/" + encodeURIComponent(el.dataset.id), "DELETE");
      toast("软件包已删除"); await refreshData(); render(); return;
    case "submit-dispatch": {
      const sid = $("#disp-sw")?.value;
      const tids = Array.from(document.querySelectorAll('input[name="disp-term"]:checked')).map(x => x.value);
      if (!sid) { toast("请先上传自定义软件"); return; }
      if (!tids.length) { toast("请至少勾选一台目标终端"); return; }
      try {
        const r = await api("/api/software/dispatch", "POST", { software_id: Number(sid), terminal_ids: tids, operator: "admin" });
        closeModal(); toast(r.message || "软件分发任务已创建");
        await refreshData(); render();
      } catch (err) { toast("下发失败：" + err.message); }
      return;
    }
    case "submit-term": {
      const id = $("#nt-id").value.trim();
      if (!id) { toast("请填写终端标识"); return; }
      await api("/api/terminals", "POST", {
        id, name: $("#nt-name").value.trim() || id, ip: $("#nt-ip").value.trim() || "-",
        os: $("#nt-os").value, status: "offline", last_seen: "-", monitors: 1
      });
      closeModal(); toast("终端已添加"); await refreshData(); render(); return;
    }
    case "submit-ticket":
      await api("/api/tickets", "POST", {
        title: $("#tk-title").value.trim() || "未命名工单", applicant: $("#tk-user").value.trim() || "admin",
        terminal_id: selectedTerminal()?.id || "-", priority: $("#tk-prio").value,
        status: "待处理", content: $("#tk-desc").value.trim()
      });
      closeModal(); toast("工单已提交"); await refreshData(); render(); return;
  }
});

document.addEventListener("change", async (e) => {
  if (e.target.dataset.filter) {
    state.filters[state.activeNav] = { ...(state.filters[state.activeNav] || {}), [e.target.dataset.filter]: e.target.value };
    render();
  } else if (e.target.dataset.action === "desensitize") {
    state.desensitize = e.target.value;
    await api("/api/bootstrap/settings", "POST", { key: "desensitize", value: state.desensitize });
    toast("画面脱敏级别：" + state.desensitize);
  }
});

document.addEventListener("input", (e) => {
  if (e.target.dataset.search) {
    state.search = e.target.value;
    const pos = e.target.selectionStart;
    render();
    const inp = document.querySelector("[data-search]");
    if (inp) { inp.focus(); inp.setSelectionRange(pos, pos); }
  }
});

/* ================= 启动 ================= */
(async function init() {
  clockTick(); setInterval(clockTick, 1000);
  bindRemoteKeyboard();
  document.querySelector(".admin-name")?.addEventListener("click", () => openModal("password"));
  await refreshData();
  state.desensitize = state.data.settings?.desensitize || "脱敏(高清洗)";
  render();
  // 关闭/刷新页面时主动结束远程与推流，避免后台残留会话
  window.addEventListener("beforeunload", () => {
    const tid = state.remoteId || state.liveId;
    if (!tid) return;
    const path = state.remoteId ? "/api/remote/stop" : "/api/live/stop";
    fetch(path, { method: "POST", keepalive: true, credentials: "same-origin",
      headers: { "Content-Type": "application/json" }, body: JSON.stringify({ terminal_id: tid }) }).catch(() => {});
  });
  setInterval(async () => {
    // 实时画面活跃时不整页重绘，避免重建画面元素打断连续显示
    const quietLive = state.activeNav === "realtime" && !!state.liveId;
    if (state.autoRefresh || state.activeNav === "software") {
      await refreshData();
      if (!quietLive) render();
    } else {
      const old = state.data.stats?.pending_alerts;
      try {
        const s = await api("/api/stats");
        if (s.pending_alerts !== old) { await refreshData(); if (!quietLive) render(); }
      } catch (e) {}
    }
    // 远程桌面会话状态：过期或终端离线时自动退出
    if (state.remoteId) {
      try {
        const st = await api("/api/remote/status?terminal_id=" + encodeURIComponent(state.remoteId));
        if (st.rects && st.rects.length) state.remoteRects = st.rects;
        if (!st.active) await stopRemoteDesktop(true);
      } catch (e) {}
    }
    // 终端离线时立即停止订阅；临时断流由逐帧轮询的看门狗自动重连
    if (state.liveId) {
      const t = (state.data.terminals || []).find(x => x.id === state.liveId);
      if (t && t.status === "offline") {
        await stopRemoteDesktop(true);
        await stopLive();
        toast("实时画面已中断：终端已离线");
      }
    }
  }, 8000);
})();
