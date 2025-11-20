@echo off
REM ===============================================
REM 停止所有n8n实例
REM ===============================================

echo ===============================================
echo 停止所有n8n实例
echo ===============================================
echo.

REM 查找所有n8n进程
echo 正在查找n8n进程...
tasklist | findstr /i "node.exe" >nul
if errorlevel 1 (
    echo [INFO] 未发现运行中的Node.js进程
    echo.
    pause
    exit /b 0
)

echo.
echo 发现以下Node.js进程:
tasklist | findstr /i "node.exe"
echo.

REM 询问确认
set /p CONFIRM="是否要停止所有n8n实例? (Y/N): "
if /i not "%CONFIRM%"=="Y" (
    echo 已取消
    pause
    exit /b 0
)

echo.
echo 正在停止所有n8n相关进程...

REM 关闭所有带有"n8n-port-"标题的窗口
for /f "tokens=2" %%i in ('tasklist /v /fi "WINDOWTITLE eq n8n-port-*" ^| findstr /i "cmd.exe"') do (
    echo 停止进程 PID: %%i
    taskkill /PID %%i /F
)

REM 备选方案：如果上面的方法不起作用，强制关闭所有包含n8n的node进程
REM 注意：这可能会影响其他Node.js应用
echo.
set /p FORCE="是否强制关闭所有Node.js进程? (Y/N): "
if /i "%FORCE%"=="Y" (
    taskkill /F /IM node.exe
    echo 已强制关闭所有Node.js进程
)

echo.
echo ===============================================
echo 完成!
echo ===============================================
pause
