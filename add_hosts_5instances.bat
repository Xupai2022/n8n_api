@echo off
REM ===============================================
REM 添加5个n8n实例的hosts记录
REM 需要管理员权限运行
REM ===============================================

echo 检查管理员权限...
net session >nul 2>&1
if %errorLevel% neq 0 (
    echo [ERROR] 需要管理员权限！
    echo 请右键点击此文件，选择"以管理员身份运行"
    pause
    exit /b 1
)

echo.
echo 准备添加以下hosts记录:
echo   127.0.0.1 n8n-1.local
echo   127.0.0.1 n8n-2.local
echo   127.0.0.1 n8n-3.local
echo   127.0.0.1 n8n-4.local
echo   127.0.0.1 n8n-5.local
echo.

set HOSTS_FILE=%SystemRoot%\System32\drivers\etc\hosts

REM 检查是否已经添加
findstr /C:"n8n-1.local" "%HOSTS_FILE%" >nul
if %errorLevel% equ 0 (
    echo [INFO] n8n-1.local 已存在
) else (
    echo 127.0.0.1 n8n-1.local >> "%HOSTS_FILE%"
    echo [OK] 已添加 n8n-1.local
)

findstr /C:"n8n-2.local" "%HOSTS_FILE%" >nul
if %errorLevel% equ 0 (
    echo [INFO] n8n-2.local 已存在
) else (
    echo 127.0.0.1 n8n-2.local >> "%HOSTS_FILE%"
    echo [OK] 已添加 n8n-2.local
)

findstr /C:"n8n-3.local" "%HOSTS_FILE%" >nul
if %errorLevel% equ 0 (
    echo [INFO] n8n-3.local 已存在
) else (
    echo 127.0.0.1 n8n-3.local >> "%HOSTS_FILE%"
    echo [OK] 已添加 n8n-3.local
)

findstr /C:"n8n-4.local" "%HOSTS_FILE%" >nul
if %errorLevel% equ 0 (
    echo [INFO] n8n-4.local 已存在
) else (
    echo 127.0.0.1 n8n-4.local >> "%HOSTS_FILE%"
    echo [OK] 已添加 n8n-4.local
)

findstr /C:"n8n-5.local" "%HOSTS_FILE%" >nul
if %errorLevel% equ 0 (
    echo [INFO] n8n-5.local 已存在
) else (
    echo 127.0.0.1 n8n-5.local >> "%HOSTS_FILE%"
    echo [OK] 已添加 n8n-5.local
)

echo.
echo [SUCCESS] hosts记录配置完成！
echo.
echo 现在可以使用以下地址访问n8n实例:
echo   http://n8n-1.local:5678  (端口5678)
echo   http://n8n-2.local:5679  (端口5679)
echo   http://n8n-3.local:5680  (端口5680)
echo   http://n8n-4.local:5681  (端口5681)
echo   http://n8n-5.local:5682  (端口5682)
echo.
echo 每个域名的cookie是独立的，可以同时登录不同账号！
echo.
pause
