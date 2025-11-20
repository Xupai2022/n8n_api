@echo off
REM ===============================================
REM 批量启动多个n8n实例
REM ===============================================
REM 使用方法：
REM   start_multiple_n8n.bat 5678 5679 5680
REM   (启动3个n8n实例，端口分别为5678, 5679, 5680)
REM
REM 停止所有实例：
REM   stop_n8n_instances.bat
REM ===============================================

setlocal enabledelayedexpansion

echo ===============================================
echo 批量启动N8N实例
echo ===============================================
echo.

REM 检查是否提供了端口参数
if "%1"=="" (
    echo [ERROR] 请提供至少一个端口号
    echo.
    echo 使用方法:
    echo   start_multiple_n8n.bat 5678 5679 5680
    echo.
    pause
    exit /b 1
)

REM 检查n8n是否已安装
where n8n >nul 2>&1
if errorlevel 1 (
    echo [ERROR] n8n未安装或未添加到PATH
    echo.
    echo 请先安装n8n:
    echo   npm install -g n8n
    echo.
    pause
    exit /b 1
)

REM 获取工作流文件路径（假设在当前目录下）
set WORKFLOW_FILE=%~dp0mss工作流.json
if not exist "%WORKFLOW_FILE%" (
    echo [WARNING] 未找到工作流文件: %WORKFLOW_FILE%
    echo 将启动空白n8n实例，你需要手动导入工作流
    echo.
)

REM 创建日志目录
set LOG_DIR=%~dp0n8n_logs
if not exist "%LOG_DIR%" (
    mkdir "%LOG_DIR%"
    echo [INFO] 创建日志目录: %LOG_DIR%
)

echo 准备启动n8n实例...
echo 日志目录: %LOG_DIR%
echo.

REM 遍历所有端口参数
set COUNT=0
:loop
if "%1"=="" goto end_loop

set PORT=%1
set /a COUNT+=1

echo [%COUNT%] 启动n8n实例于端口 %PORT% ...

REM 启动n8n实例（后台运行）
start "n8n-port-%PORT%" cmd /c "n8n start --port %PORT% > %LOG_DIR%\n8n_port_%PORT%.log 2>&1"

echo     - 进程标题: n8n-port-%PORT%
echo     - 访问地址: http://localhost:%PORT%
echo     - Webhook URL: http://localhost:%PORT%/webhook/mss-webhook
echo     - 日志文件: %LOG_DIR%\n8n_port_%PORT%.log
echo.

REM 等待1秒，避免启动冲突
timeout /t 1 /nobreak >nul

shift
goto loop

:loop_end

echo ===============================================
echo 启动完成!
echo ===============================================
echo 总计启动了 %COUNT% 个n8n实例
echo.
echo 提示:
echo 1. 每个实例都会在独立的命令窗口中运行
echo 2. 请在每个实例的Web界面中手动导入工作流文件
echo 3. 工作流文件路径: %WORKFLOW_FILE%
echo 4. 确保每个实例的Webhook都已激活
echo.
echo 查看日志:
echo   type %LOG_DIR%\n8n_port_5678.log
echo.
echo 停止所有实例:
echo   stop_n8n_instances.bat
echo ===============================================
echo.
pause
