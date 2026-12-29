@echo off
chcp 936 >nul
cd /d "%~dp0"
title 终端审计系统 - 管理端控制台
echo ============================================
echo   终端审计系统 - 管理端
echo ============================================
echo.
tasklist /FI "IMAGENAME eq 终端审计控制台.exe" | find /I "终端审计控制台.exe" >nul
if not errorlevel 1 (
  echo 控制台已经在运行，正在打开管理页面...
  start "" "http://127.0.0.1:8765"
  goto end
)
echo 正在启动控制台服务，请稍候...
start "" "%~dp0终端审计控制台.exe"
timeout /t 3 >nul
echo.
echo 本机管理地址: http://127.0.0.1:8765
echo 默认管理员账号: admin / admin123（首次登录后请立即修改密码）
echo 员工端安装包: 登录后进入左侧「部署中心」下载，或运行「生成员工端安装包.bat」
echo.
echo 首次部署请右键「放行防火墙(管理员运行).bat」以管理员身份运行一次。
echo 关闭本窗口不会停止后台服务。
start "" "http://127.0.0.1:8765"
:end
echo.
pause
