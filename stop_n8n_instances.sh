#!/bin/bash
# ===============================================
# 停止所有n8n实例 (Bash版本)
# ===============================================

echo "==============================================="
echo "停止所有n8n实例"
echo "==============================================="
echo ""

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PID_FILE="$SCRIPT_DIR/n8n_pids.txt"

# 方法1: 使用保存的PID文件
if [ -f "$PID_FILE" ]; then
    echo "从PID文件停止实例: $PID_FILE"
    echo ""

    while IFS= read -r PID; do
        if [ -n "$PID" ]; then
            if ps -p "$PID" > /dev/null 2>&1; then
                echo "停止进程 PID: $PID"
                kill "$PID" 2>/dev/null
            else
                echo "进程 PID $PID 已经不存在"
            fi
        fi
    done < "$PID_FILE"

    # 删除PID文件
    rm -f "$PID_FILE"
    echo ""
    echo "已从PID文件停止所有实例"
else
    echo "[INFO] 未找到PID文件: $PID_FILE"
fi

# 方法2: 查找并停止所有n8n进程
echo ""
echo "查找并停止所有n8n进程..."

# 查找所有包含"n8n start --port"的进程
PIDS=$(ps aux | grep "n8n start --port" | grep -v grep | awk '{print $2}')

if [ -z "$PIDS" ]; then
    echo "[INFO] 未发现运行中的n8n进程"
else
    echo "发现以下n8n进程:"
    ps aux | grep "n8n start --port" | grep -v grep
    echo ""

    for PID in $PIDS; do
        echo "停止进程 PID: $PID"
        kill "$PID" 2>/dev/null
    done

    echo ""
    echo "等待3秒..."
    sleep 3

    # 强制杀死仍在运行的进程
    REMAINING=$(ps aux | grep "n8n start --port" | grep -v grep | awk '{print $2}')
    if [ -n "$REMAINING" ]; then
        echo "强制停止残留进程..."
        for PID in $REMAINING; do
            echo "强制停止 PID: $PID"
            kill -9 "$PID" 2>/dev/null
        done
    fi
fi

echo ""
echo "==============================================="
echo "完成!"
echo "==============================================="
echo ""
echo "验证所有进程已停止:"
echo "  ps aux | grep n8n"
echo ""
