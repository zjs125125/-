@echo off
chcp 936 >nul
cd /d "%~dp0"
title 修改控制台服务器地址
echo ============================================
echo   修改控制台服务器地址（无需重装）
echo ============================================
echo.
set /p NEWIP=请输入后台电脑新的内网IP, 如 192.168.1.100:
if "%NEWIP%"=="" goto cancel
set "NEWURL=http://%NEWIP%:8765"
> agent_config.json echo {
>> agent_config.json echo   "server": "%NEWURL%",
>> agent_config.json echo   "servers": ["%NEWURL%", "http://__BACKUP_HOST__:8765"],
>> agent_config.json echo   "interval": 3
>> agent_config.json echo }
set "AGENT_EXE="
for %%f in ("%~dp0*.exe") do (
  set "AGENT_EXE=%%~f"
  taskkill /F /IM "%%~nxf" >nul 2>&1
)
ping -n 2 127.0.0.1 >nul
if not "%AGENT_EXE%"=="" start "" "%AGENT_EXE%" --install-autostart
echo.
echo 已更新为 %NEWURL% 并重新启动 Agent。
goto end
:cancel
echo 未输入地址，已取消。
:end
echo.
pause
