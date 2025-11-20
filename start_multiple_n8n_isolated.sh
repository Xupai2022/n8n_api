#!/bin/bash
# ===============================================
# 启动多个独立数据目录的n8n实例
# ===============================================
# 每个实例使用独立的数据库副本，避免SQLite锁定问题
# ===============================================

echo "==============================================="
echo "批量启动N8N实例 (独立数据模式)"
echo "==============================================="
echo ""

# 检查是否提供了端口参数
if [ $# -eq 0 ]; then
    echo "[ERROR] 请提供至少一个端口号"
    echo ""
    echo "使用方法:"
    echo "  bash start_multiple_n8n_isolated.sh 5678 5679 5680"
    echo ""
    exit 1
fi

# n8n路径配置
N8N_PATH="/d/Users/User/Desktop/n8n/bin/n8n"

# 检查n8n是否存在
if [ ! -f "$N8N_PATH" ]; then
    echo "[ERROR] n8n未找到: $N8N_PATH"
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

    # 使用独立的数据目录
    N8N_USER_FOLDER="$SCRIPT_DIR/.n8n_port_$PORT"

    # 检查数据目录是否存在
    if [ ! -d "$N8N_USER_FOLDER" ]; then
        echo "  [WARNING] 数据目录不存在: $N8N_USER_FOLDER"
        echo "  请先运行: ./setup_multi_n8n.sh $@"
        echo ""
        continue
    fi

    # 检查数据库是否存在
    if [ ! -f "$N8N_USER_FOLDER/database.sqlite" ]; then
        echo "  [WARNING] 数据库文件不存在: $N8N_USER_FOLDER/database.sqlite"
        echo "  请先运行: ./setup_multi_n8n.sh $@"
        echo ""
        continue
    fi

    # 启动n8n实例（后台运行）
    # 使用环境变量指定端口和数据目录
    N8N_PORT="$PORT" \
    N8N_USER_FOLDER="$N8N_USER_FOLDER" \
    N8N_HOST="0.0.0.0" \
    N8N_SECURE_COOKIE="false" \
    "$N8N_PATH" start > "$LOG_DIR/n8n_port_$PORT.log" 2>&1 &
    PID=$!
    PIDS+=($PID)

    echo "    - 进程 PID: $PID"
    echo "    - 访问地址: http://localhost:$PORT"
    echo "    - Webhook URL: http://localhost:$PORT/webhook/mss-webhook"
    echo "    - 数据目录: $N8N_USER_FOLDER"
    echo "    - 日志文件: $LOG_DIR/n8n_port_$PORT.log"
    echo ""

    # 等待1秒，避免启动冲突
    sleep 1
done

if [ ${#PIDS[@]} -eq 0 ]; then
    echo "[ERROR] 没有成功启动任何实例"
    echo "请先运行: ./setup_multi_n8n.sh $@"
    exit 1
fi

# 保存PIDs到文件，方便后续停止
PID_FILE="$SCRIPT_DIR/n8n_pids.txt"
printf "%s\n" "${PIDS[@]}" > "$PID_FILE"

echo "==============================================="
echo "启动完成!"
echo "==============================================="
echo "总计启动了 ${#PIDS[@]} 个n8n实例"
echo "进程PIDs已保存到: $PID_FILE"
echo ""
echo "提示:"
echo "1. 每个实例使用独立的数据库副本"
echo "2. 所有实例共享相同的账号和凭证"
echo "3. 工作流已经存在，但需要在每个实例中激活"
echo "4. 等待30秒让所有实例完全启动"
echo ""
echo "查看日志:"
echo "  tail -f $LOG_DIR/n8n_port_5678.log"
echo ""
echo "验证所有端口:"
echo "  netstat -ano | grep LISTENING | grep 567"
echo ""
echo "停止所有实例:"
echo "  ./stop_n8n_instances.sh"
echo "==============================================="
echo ""
