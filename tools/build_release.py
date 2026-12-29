#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建可交付给其他公司的独立发行包（管理端 + 员工端）"""
import os
import shutil
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REL = os.path.join(ROOT, "release")
BUILD = os.path.join(REL, "build")
TMP = os.path.join(REL, "_tmp")
MGR = os.path.join(REL, "管理端")
TPL = os.path.join(MGR, "employee_template")
PY = sys.executable


def gbk_crlf(src, dst=None):
    """把文本脚本规范为 GBK + CRLF（Windows cmd 默认编码）"""
    dst = dst or src
    raw = open(src, "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        text = raw.decode("gbk")
    text = text.replace("\r\n", "\n").replace("\n", "\r\n")
    open(dst, "wb").write(text.encode("gbk"))


def pyinstaller(script, name, extra=()):
    cmd = [PY, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
           "--noconsole", "--name", name, "--distpath", BUILD,
           "--workpath", TMP, "--specpath", TMP] + list(extra) + [script]
    print("BUILD:", name, flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def copy_tree_filtered(src, dst, convert=True):
    os.makedirs(dst, exist_ok=True)
    for name in os.listdir(src):
        s = os.path.join(src, name)
        if not os.path.isfile(s):
            continue
        d = os.path.join(dst, name)
        if convert and name.lower().endswith((".bat", ".txt")):
            gbk_crlf(s, d)
        else:
            shutil.copy2(s, d)


def zip_dir(src, out, prefix=""):
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, _, files in os.walk(src):
            for f in sorted(files):
                full = os.path.join(dirpath, f)
                rel = os.path.relpath(full, src)
                zi = zipfile.ZipInfo(prefix + rel.replace("\\", "/"))
                if f.lower().endswith(".exe"):
                    z.write(full, prefix + rel.replace("\\", "/"), compress_type=zipfile.ZIP_STORED)
                else:
                    z.write(full, prefix + rel.replace("\\", "/"), compress_type=zipfile.ZIP_DEFLATED)


def main():
    os.makedirs(REL, exist_ok=True)
    # 仅清理临时构建目录；管理端目录按固定文件名覆盖写入，避免触发批量删除保护
    for p in (BUILD, TMP):
        shutil.rmtree(p, ignore_errors=True)
        os.makedirs(p, exist_ok=True)
    os.makedirs(MGR, exist_ok=True)
    os.makedirs(TPL, exist_ok=True)

    # 1. 打包管理端（含 web 静态资源）与员工端
    pyinstaller("server.py", "EndpointConsole",
                ["--add-data", os.path.join(ROOT, "web") + os.pathsep + "web"])
    pyinstaller("agent/agent.py", "EndpointAgent")
    shutil.copy2(os.path.join(BUILD, "EndpointConsole.exe"), os.path.join(MGR, "终端审计控制台.exe"))
    shutil.copy2(os.path.join(BUILD, "EndpointAgent.exe"), os.path.join(TPL, "终端审计Agent.exe"))

    # 2. 组装管理端脚本与说明
    copy_tree_filtered(os.path.join(ROOT, "release_src", "管理端"), MGR)
    open(os.path.join(MGR, "release.mode"), "w").close()
    copy_tree_filtered(os.path.join(ROOT, "release_src", "员工端"), TPL)
    shutil.copy2(os.path.join(ROOT, "deploy", "员工端", "一键安装.bat"),
                 os.path.join(TPL, "一键安装.bat"))
    gbk_crlf(os.path.join(TPL, "一键安装.bat"))
    open(os.path.join(TPL, "agent_config.json"), "w", encoding="utf-8").write("{}\n")
    open(os.path.join(TPL, "安装说明.txt"), "w", encoding="utf-8").write("此文件在生成员工端安装包时自动写入\n")

    # 3. 用当前机器信息生成示例员工端安装包
    sys.path.insert(0, ROOT)
    import server  # noqa: E402
    server.TEMPLATE_DIR = TPL  # 开发态下显式指向发行模板目录
    sample = os.path.join(REL, "终端审计Agent_员工安装包.zip")
    with open(sample, "wb") as f:
        f.write(server.make_employee_zip("http://%s:%d" % (server.lan_ip(), server.PORT),
                                         os.environ.get("COMPUTERNAME") or server.socket.gethostname()))

    # 4. 生成总交付包
    readme = os.path.join(REL, "交付说明.txt")
    open(readme, "w", encoding="gbk").write(
        "终端审计系统 - 企业发行版\r\n"
        "========================\r\n\r\n"
        "1. 把「管理端」整个文件夹拷贝到后台电脑（常开、建议固定 IP）。\r\n"
        "2. 以管理员身份运行「管理端\\放行防火墙(管理员运行).bat」。\r\n"
        "3. 双击「管理端\\启动控制台.bat」，登录 admin / admin123 并立即改密码。\r\n"
        "4. 在后台「部署中心」点「下载员工端安装包」，把 zip 发给员工安装即可。\r\n"
        "   也可运行「管理端\\生成员工端安装包.bat」离线生成。\r\n\r\n"
        "详细步骤与常见问题见「管理端\\管理员使用说明.txt」。\r\n"
        "「终端审计Agent_员工安装包.zip」是按当前构建电脑地址生成的示例包，\r\n"
        "交付给其他公司时请以目标公司管理端现场生成的包为准。\r\n"
    )
    out = os.path.join(REL, "终端审计系统_企业发行版.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, _, files in os.walk(MGR):
            for f in sorted(files):
                full = os.path.join(dirpath, f)
                rel = os.path.relpath(full, REL).replace("\\", "/")
                z.write(full, rel, compress_type=zipfile.ZIP_STORED if f.lower().endswith(".exe") else zipfile.ZIP_DEFLATED)
        z.write(readme, "交付说明.txt", compress_type=zipfile.ZIP_DEFLATED)
        z.write(sample, "终端审计Agent_员工安装包_示例.zip", compress_type=zipfile.ZIP_STORED)

    shutil.rmtree(BUILD, ignore_errors=True)
    shutil.rmtree(TMP, ignore_errors=True)
    print("RELEASE OK:", out, os.path.getsize(out), "bytes", flush=True)
    print("MANAGER:", MGR, flush=True)
    print("BASE_IP:", server.lan_ip(), flush=True)


if __name__ == "__main__":
    main()
