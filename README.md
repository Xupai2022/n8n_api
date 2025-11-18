# N8N API 模拟服务器

这是一个用于N8n自动化流程测试的模拟API服务器。

## 功能特性

- 根据UUID查询JSON数据
- 支持CORS跨域请求
- 提供示例数据结构
- 包含健康检查接口
- 支持数据创建和列表查看

## 快速开始

### 1. 激活虚拟环境
```bash
source n8n_env/Scripts/activate
```

### 2. 启动API服务器
```bash
# 方式1: 使用启动脚本
python start_api.py

# 方式2: 直接启动
source n8n_env/Scripts/activate && python mock_api_server.py
```

### 3. 访问API
- 服务器地址: http://localhost:5000
- API文档: http://localhost:5000
- 健康检查: http://localhost:5000/api/health

## API 接口说明

### 1. 根据UUID查询数据
```
GET /api/data/{uuid}
```

**示例请求:**
```bash
curl http://localhost:5000/api/data/550e8400-e29b-41d4-a716-446655440000
```

**响应格式:**
```json
{
  "success": true,
  "data": {
    "uuid": "550e8400-e29b-41d4-a716-446655440000",
    "name": "示例数据",
    "description": "这是一个示例JSON数据结构",
    "timestamp": "2024-01-01T12:00:00",
    "status": "active",
    "metadata": {
      "created_by": "n8n_api_test",
      "version": "1.0",
      "environment": "development"
    },
    "content": {
      "title": "留空的内容字段",
      "body": "这里可以填写您需要的具体内容",
      "tags": ["n8n", "api", "test"],
      "custom_fields": {}
    }
  },
  "message": "返回示例数据结构"
}
```

### 2. 创建数据 (可选)
```
POST /api/data
Content-Type: application/json
```

**请求体示例:**
```json
{
  "name": "测试数据",
  "description": "这是一个测试数据"
}
```

### 3. 查看所有数据
```
GET /api/data
```

### 4. 健康检查
```
GET /api/health
```

## 在N8n中使用

1. 在N8n工作流中添加 "HTTP Request" 节点
2. 设置请求方法为 `GET`
3. 设置URL为: `http://localhost:5000/api/data/{{uuid}}`
4. 可以在N8n中传递UUID变量来查询不同的数据

## 自定义数据

您可以修改 `mock_api_server.py` 文件中的 `sample_data` 对象来自定义返回的JSON数据结构。

## 注意事项

- 确保API服务器在N8n调用时正在运行
- 默认端口为5000，如果冲突可以修改 `mock_api_server.py` 中的端口设置
- 数据存储在内存中，重启服务器后会清空