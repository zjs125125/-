@echo off
chcp 936 >nul
cd /d "%~dp0"
title 生成员工端安装包
echo ============================================
echo   生成员工端安装包
echo ============================================
echo.
echo 员工端会自动连接本管理端电脑，请确认输入的是本机的局域网IP。
echo （直接回车则自动检测本机IP）
echo.
set /p SERVERIP=请输入管理端局域网IP:
"%~dp0终端审计控制台.exe" --make-employee-zip %SERVERIP%
echo.
if exist "员工端安装包生成结果.txt" type "员工端安装包生成结果.txt"
echo.
echo 生成的 zip 文件位于本文件夹，可直接发送给员工。
echo.
pause
