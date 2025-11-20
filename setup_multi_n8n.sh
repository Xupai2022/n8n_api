#!/bin/bash
# ===============================================
# 为多端口n8n实例准备数据目录
# ===============================================
# 这个脚本会：
# 1. 为每个端口创建独立的数据目录
# 2. 从原始目录复制数据库和配置
# 3. 这样每个实例都有相同的初始数据（账号、凭证等）
# ===============================================

echo "==============================================="
echo "准备多端口N8N实例的数据目录"
echo "==============================================="
echo ""

# 原始数据目录
SOURCE_DIR="/c/Users/User/.n8n"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# 检查原始数据目录
if [ ! -d "$SOURCE_DIR" ]; then
    echo "[ERROR] 原始数据目录不存在: $SOURCE_DIR"
    exit 1
fi

# 检查数据库文件
if [ ! -f "$SOURCE_DIR/database.sqlite" ]; then
    echo "[ERROR] 数据库文件不存在: $SOURCE_DIR/database.sqlite"
    exit 1
fi

echo "原始数据目录: $SOURCE_DIR"
echo "数据库大小: $(du -h "$SOURCE_DIR/database.sqlite" | cut -f1)"
echo ""

# 端口列表
if [ $# -eq 0 ]; then
    PORTS=(5678 5679 5680)
    echo "使用默认端口: ${PORTS[@]}"
else
    PORTS=("$@")
    echo "使用指定端口: ${PORTS[@]}"
fi

echo ""
read -p "是否继续为这些端口准备数据目录? (y/n): " CONFIRM
if [ "$CONFIRM" != "y" ] && [ "$CONFIRM" != "Y" ]; then
    echo "已取消"
    exit 0
fi

echo ""

# 为每个端口创建数据目录
for PORT in "${PORTS[@]}"; do
    TARGET_DIR="$SCRIPT_DIR/.n8n_port_$PORT"

    echo "[$PORT] 准备数据目录: $TARGET_DIR"

    # 删除旧目录（如果存在）
    if [ -d "$TARGET_DIR" ]; then
        echo "  - 删除旧目录..."
        rm -rf "$TARGET_DIR"
    fi

    # 创建新目录
    mkdir -p "$TARGET_DIR"

    # 复制数据库
    echo "  - 复制数据库..."
    cp "$SOURCE_DIR/database.sqlite" "$TARGET_DIR/"

    # 复制配置文件（如果存在）
    if [ -f "$SOURCE_DIR/config" ]; then
        echo "  - 复制配置文件..."
        cp "$SOURCE_DIR/config" "$TARGET_DIR/"
    fi

    # 创建必要的子目录
    mkdir -p "$TARGET_DIR/binaryData"
    mkdir -p "$TARGET_DIR/nodes"

    # 如果有自定义凭证，也复制过来
    # 注意：凭证数据已经在database.sqlite中，这里主要是保持目录结构一致

    echo "  - 完成!"
    echo ""
done

echo "==============================================="
echo "数据目录准备完成！"
echo "==============================================="
echo ""
echo "下一步："
echo "1. 运行启动脚本："
echo "   ./start_multiple_n8n_isolated.sh ${PORTS[@]}"
echo ""
echo "2. 在浏览器中访问每个实例："
for PORT in "${PORTS[@]}"; do
    echo "   http://localhost:$PORT"
done
echo ""
echo "3. 每个实例都有相同的账号和凭证数据"
echo "4. 工作流需要在每个实例中单独激活"
echo "==============================================="
