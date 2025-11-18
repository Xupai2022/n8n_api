@echo off
echo ====================================
echo N8N API 模拟服务器启动器
echo ====================================
echo.

:: 检查虚拟环境是否存在
if not exist "n8n_env\Scripts\python.exe" (
    echo 错误: 虚拟环境未找到，正在创建...
    python -m venv n8n_env
    if errorlevel 1 (
        echo 创建虚拟环境失败，请检查Python安装
        pause
        exit /b 1
    )
)

echo 正在激活虚拟环境并启动API服务器...
echo 服务器地址: http://localhost:5000
echo 健康检查: http://localhost:5000/api/health
echo 按 Ctrl+C 停止服务器
echo.

:: 激活虚拟环境并启动服务器
call n8n_env\Scripts\activate.bat && python mock_api_server.py

echo.
echo 服务器已停止
pause