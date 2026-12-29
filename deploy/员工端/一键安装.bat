@echo off
chcp 936 >nul
cd /d "%~dp0"
title 终端审计 Agent 安装
echo ============================================
echo   终端审计系统 - 员工端安装 / 升级
echo ============================================
echo.
echo 正在结束旧版 Agent 并安装最新版，请稍候...
taskkill /F /IM "终端审计Agent.exe" >nul 2>&1
ping -n 2 127.0.0.1 >nul
set "AGENT_EXE="
for %%f in ("%~dp0*.exe") do set "AGENT_EXE=%%~f"
if "%AGENT_EXE%"=="" (
  echo 未找到 终端审计Agent.exe，请确认压缩包已完整解压！
  pause
  exit /b 1
)
start "" "%AGENT_EXE%" --install-autostart
ping -n 3 127.0.0.1 >nul
echo.
echo 安装完成！程序已在后台运行，并已设置开机自动启动。
echo 无需任何操作，关闭本窗口即可。
echo.
pause
