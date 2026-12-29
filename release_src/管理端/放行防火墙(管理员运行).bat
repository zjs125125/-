@echo off
chcp 936 >nul
cd /d "%~dp0"
title 放行控制台端口 8765
net session >nul 2>&1
if errorlevel 1 (
  echo 本脚本需要管理员权限，请右键选择「以管理员身份运行」！
  echo.
  pause
  exit /b 1
)
netsh advfirewall firewall delete rule name="终端审计系统 8765" >nul 2>&1
netsh advfirewall firewall add rule name="终端审计系统 8765" dir=in action=allow protocol=TCP localport=8765
echo.
echo 已放行 TCP 8765 入站端口，员工电脑现在可以访问管理端。
echo 注意：若公司网络划分了 VLAN 或有硬件防火墙，还需网络管理员放行该端口。
echo.
pause
