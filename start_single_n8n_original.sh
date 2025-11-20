#!/bin/bash
# ===============================================
# 使用原始数据目录启动单个n8n实例
# ===============================================
# 用于导出工作流、配置等操作
# ===============================================

echo "==============================================="
echo "启动单个N8N实例（使用原始数据）"
echo "==============================================="
echo ""

# n8n路径配置
N8N_PATH="/d/Users/User/Desktop/n8n/bin/n8n"

# 检查n8n是否存在
if [ ! -f "$N8N_PATH" ]; then
    echo "[ERROR] n8n未找到: $N8N_PATH"
    exit 1
fi

# 原始数据目录
ORIGINAL_DATA_DIR="/c/Users/User/.n8n"

# 检查原始数据目录
if [ ! -d "$ORIGINAL_DATA_DIR" ]; then
    echo "[ERROR] 原始数据目录不存在: $ORIGINAL_DATA_DIR"
    exit 1
fi

# 默认端口
PORT=${1:-5678}

echo "[INFO] n8n路径: $N8N_PATH"
echo "[INFO] 数据目录: $ORIGINAL_DATA_DIR"
echo "[INFO] 端口: $PORT"
echo ""

# 获取当前目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$SCRIPT_DIR/n8n_logs"

# 创建日志目录
mkdir -p "$LOG_DIR"

LOG_FILE="$LOG_DIR/n8n_original.log"

echo "启动n8n实例..."
echo ""
echo "访问地址: http://localhost:$PORT"
echo "数据目录: $ORIGINAL_DATA_DIR"
echo "日志文件: $LOG_FILE"
echo ""
echo "按 Ctrl+C 停止实例"
echo ""
echo "==============================================="
echo ""

# 启动n8n实例（前台运行，方便查看日志）
N8N_PORT="$PORT" \
N8N_USER_FOLDER="$ORIGINAL_DATA_DIR" \
N8N_HOST="0.0.0.0" \
"$N8N_PATH" start 2>&1 | tee "$LOG_FILE"
