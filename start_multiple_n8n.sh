#!/bin/bash
# ===============================================
# 批量启动多个n8n实例 (Bash版本)
# ===============================================
# 使用方法：
#   bash start_multiple_n8n.sh 5678 5679 5680
#   (启动3个n8n实例，端口分别为5678, 5679, 5680)
# ===============================================

echo "==============================================="
echo "批量启动N8N实例"
echo "==============================================="
echo ""

# 检查是否提供了端口参数
if [ $# -eq 0 ]; then
    echo "[ERROR] 请提供至少一个端口号"
    echo ""
    echo "使用方法:"
    echo "  bash start_multiple_n8n.sh 5678 5679 5680"
    echo ""
    exit 1
fi

# n8n路径配置
N8N_PATH="/d/Users/User/Desktop/n8n/bin/n8n"

# 检查n8n是否存在
if [ ! -f "$N8N_PATH" ]; then
    echo "[ERROR] n8n未找到: $N8N_PATH"
    echo ""
    echo "请检查n8n安装路径是否正确"
    echo ""
    exit 1
fi

echo "[INFO] 使用n8n路径: $N8N_PATH"

# 获取当前目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$SCRIPT_DIR/n8n_logs"

# 创建日志目录
if [ ! -d "$LOG_DIR" ]; then
    mkdir -p "$LOG_DIR"
    echo "[INFO] 创建日志目录: $LOG_DIR"
fi

echo "准备启动n8n实例..."
echo "日志目录: $LOG_DIR"
echo ""

COUNT=0
PIDS=()

# 遍历所有端口参数
for PORT in "$@"; do
    COUNT=$((COUNT + 1))

    echo "[$COUNT] 启动n8n实例于端口 $PORT ..."

    # 使用共享的原始数据目录（包含账号、工作流等）
    # 注意：SQLite数据库只支持单个写入者，多实例会有冲突风险
    # 生产环境建议使用PostgreSQL
    SHARED_N8N_FOLDER="/c/Users/User/.n8n"

    # 启动n8n实例（后台运行）
    # 使用环境变量指定端口和数据目录
    N8N_PORT="$PORT" \
    N8N_USER_FOLDER="$SHARED_N8N_FOLDER" \
    N8N_HOST="0.0.0.0" \
    "$N8N_PATH" start > "$LOG_DIR/n8n_port_$PORT.log" 2>&1 &
    PID=$!
    PIDS+=($PID)

    echo "    - 进程 PID: $PID"
    echo "    - 访问地址: http://localhost:$PORT"
    echo "    - Webhook URL: http://localhost:$PORT/webhook/mss-webhook"
    echo "    - 日志文件: $LOG_DIR/n8n_port_$PORT.log"
    echo ""

    # 等待1秒，避免启动冲突
    sleep 1
done

# 保存PIDs到文件，方便后续停止
PID_FILE="$SCRIPT_DIR/n8n_pids.txt"
printf "%s\n" "${PIDS[@]}" > "$PID_FILE"

echo "==============================================="
echo "启动完成!"
echo "==============================================="
echo "总计启动了 $COUNT 个n8n实例"
echo "进程PIDs已保存到: $PID_FILE"
echo ""
echo "提示:"
echo "1. 每个实例都在后台运行"
echo "2. 请在每个实例的Web界面中手动导入工作流文件"
echo "3. 工作流文件路径: $SCRIPT_DIR/mss工作流.json"
echo "4. 确保每个实例的Webhook都已激活"
echo ""
echo "查看日志:"
echo "  tail -f $LOG_DIR/n8n_port_5678.log"
echo ""
echo "查看所有运行的n8n进程:"
echo "  ps aux | grep n8n"
echo ""
echo "停止所有实例:"
echo "  bash stop_n8n_instances.sh"
echo "  或者: kill \$(cat n8n_pids.txt)"
echo "==============================================="
echo ""
