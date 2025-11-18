# N8N API 模拟服务器使用指南

## 快速启动

### Windows 用户
```bash
# 方式1: 双击运行批处理文件
start_server.bat

# 方式2: 命令行启动
start_server.bat
```

### 命令行启动
```bash
# 激活虚拟环境并启动
source n8n_env/Scripts/activate && python mock_api_server.py

# 或者使用启动脚本
python start_api.py
```

## 在 N8N 中使用

### 1. 配置 HTTP Request 节点
- **Method**: GET
- **URL**: `http://localhost:5000/api/data/{{id}}`
- **Headers**:
  - Content-Type: application/json

### 2. 使用变量传递 ID
在 N8N 工作流中，您可以：
- 使用前置节点的输出作为 ID
- 手动设置 ID 变量
- 从外部数据源获取 ID
- 支持任意格式的ID（如：alert-1762147734-a7d833442f8da6）

### 3. 示例 N8N 工作流配置

```
[Start Node] -> [Set Variable UUID] -> [HTTP Request API] -> [Process Response]
```

#### Set Variable 节点配置:
```json
{
  "id": "alert-1762147734-a7d833442f8da6"
}
```

#### HTTP Request 节点配置:
```
Method: GET
URL: http://localhost:5000/api/data/{{id}}
```

### 支持的ID格式示例
- 标准UUID: `550e8400-e29b-41d4-a716-446655440000`
- 警告格式: `alert-1762147734-a7d833442f8da6`
- 用户ID: `user123`
- 订单号: `order-456`
- 任意自定义格式

## API 响应格式

### 成功响应
```json
{
  "success": true,
  "data": {
    "uuid": "550e8400-e29b-41d4-a716-446655440000",
    "name": "示例数据",
    "description": "这是您可以自定义的JSON数据",
    "timestamp": "2024-01-01T12:00:00",
    "status": "active",
    "metadata": {
      "created_by": "n8n_api_test",
      "version": "1.0",
      "environment": "development"
    },
    "content": {
      "title": "您可以修改这里的内容",
      "body": "自定义数据内容",
      "tags": ["n8n", "api", "test"],
      "custom_fields": {}
    }
  },
  "message": "数据查询成功"
}
```

### 错误响应
```json
{
  "success": false,
  "error": "Invalid UUID format",
  "message": "请提供有效的UUID格式"
}
```

## 测试命令

### 使用 curl 测试
```bash
# 健康检查
curl http://localhost:5000/api/health

# UUID查询测试
curl http://localhost:5000/api/data/550e8400-e29b-41d4-a716-446655440000

# 创建数据测试
curl -X POST http://localhost:5000/api/data \
  -H "Content-Type: application/json" \
  -d '{"name":"测试数据","description":"测试"}'
```

### 使用 Python 测试
```bash
# 运行完整测试套件
source n8n_env/Scripts/activate && python test_api.py
```

## 自定义数据

要修改返回的JSON数据结构，请编辑 `mock_api_server.py` 文件中的 `sample_data` 对象：

```python
sample_data = {
    "uuid": uuid_param,
    "name": "您的自定义数据名称",
    "description": "自定义描述",
    # 添加您需要的其他字段
    "custom_field": "自定义值"
}
```

## 端口配置

默认端口为 5000。如需修改，请在 `mock_api_server.py` 中更改：
```python
app.run(debug=True, host='0.0.0.0', port=5000)  # 修改端口号
```

## 故障排除

### 1. 服务器无法启动
- 检查端口 5000 是否被占用
- 确保虚拟环境正确创建和激活
- 检查 Python 和 Flask 依赖是否正确安装

### 2. N8N 无法连接 API
- 确保 API 服务器正在运行
- 检查防火墙设置
- 确认 URL 地址正确：`http://localhost:5000`

### 3. UUID 格式错误
确保传入的 UUID 符合标准格式：
`550e8400-e29b-41d4-a716-446655440000`

## 开发说明

- API 服务器运行在开发模式下
- 数据存储在内存中，重启后会清空
- 支持 CORS 跨域请求
- 包含详细的错误处理和日志输出