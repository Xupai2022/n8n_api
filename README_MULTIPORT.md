# N8N多端口并发测试指南

## 概述

本指南帮助你在本地Windows环境下通过运行多个n8n实例来实现真正的并发处理能力。

## 为什么需要多端口？

**单实例n8n的限制：**
- n8n默认使用单线程处理工作流
- 所有请求会排队串行执行
- 即使发送并发请求，服务器端也只能逐个处理

**多实例方案的优势：**
- 每个n8n实例独立处理请求
- 通过轮询分发请求到不同端口
- 并发能力 = 单实例吞吐量 × 实例数量

## 文件说明

| 文件 | 用途 |
|-----|------|
| `test_concurrent_workflow_multiport.py` | 支持多端口的并发测试脚本 |
| `start_multiple_n8n.bat` | 批量启动多个n8n实例 |
| `stop_n8n_instances.bat` | 停止所有n8n实例 |

## 快速开始

### 步骤1：启动多个n8n实例

建议根据你的CPU核心数决定实例数量：
- **6核CPU（你的配置）**：建议启动 **5-6个实例**
- 端口建议：5678, 5679, 5680, 5681, 5682, 5683

```bash
# 方式1：使用批处理脚本（推荐）
start_multiple_n8n.bat 5678 5679 5680 5681 5682

# 方式2：手动启动（在不同的命令窗口）
# 窗口1
n8n start --port 5678

# 窗口2
n8n start --port 5679

# 窗口3
n8n start --port 5680

# ... 以此类推
```

### 步骤2：配置每个n8n实例

**重要：每个实例都需要单独配置！**

1. 在浏览器打开每个实例：
   - http://localhost:5678
   - http://localhost:5679
   - http://localhost:5680
   - ...

2. 在每个实例中：
   - 导入工作流文件：`mss工作流.json`
   - 激活工作流（点击右上角的激活开关）
   - 确认Webhook已启用

### 步骤3：运行并发测试

```bash
# 基础测试（10并发，50请求）
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --concurrent 10 --requests 50

# 可扩展性测试（推荐）
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --chart

# 自定义并发级别
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --levels 1 5 10 20 30 40 50

# 保存结果
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --save results.json --chart
```

### 步骤4：查看测试结果

测试完成后，你会看到：

```
端口负载分布:
端口        总请求      成功        失败        成功率
--------------------------------------------------
5678       10         10         0          100.0%
5679       10         10         0          100.0%
5680       10         10         0          100.0%
5681       10         10         0          100.0%
5682       10         10         0          100.0%

基本指标:
  总请求数: 50
  成功数: 50
  成功率: 100.00%
  总耗时: 4.23秒
  吞吐量: 11.82 请求/秒  ← 注意这里！
  理论最大吞吐量: 5 * 2.43 = 12.15 请求/秒
```

### 步骤5：停止所有实例

```bash
# 使用批处理脚本
stop_n8n_instances.bat

# 或者手动关闭每个命令窗口
```

## 性能预期

### 单实例性能（基准）
- 吞吐量：~2.43 请求/秒
- 平均响应时间：~0.4秒

### 多实例性能（预期）

| 实例数 | 理论吞吐量 | 预期并发能力 |
|--------|-----------|-------------|
| 1个    | 2.43 req/s | 低（排队处理） |
| 3个    | 7.29 req/s | 中（3倍提升） |
| 5个    | 12.15 req/s | 高（5倍提升） |
| 10个   | 24.30 req/s | 很高（10倍提升） |

**注意：** 实际性能会受到以下因素影响：
- CPU核心数限制
- 内存容量
- 网络延迟
- 数据库/外部API响应时间

## 建议的测试配置

### 保守配置（适合日常测试）
```bash
# 3个实例
start_multiple_n8n.bat 5678 5679 5680

# 测试
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --scalability
```

### 推荐配置（充分利用6核CPU）
```bash
# 5个实例
start_multiple_n8n.bat 5678 5679 5680 5681 5682

# 测试
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --chart
```

### 激进配置（测试极限性能）
```bash
# 10个实例（可能导致系统负载过高）
start_multiple_n8n.bat 5678 5679 5680 5681 5682 5683 5684 5685 5686 5687

# 测试
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 5683 5684 5685 5686 5687 --scalability --chart
```

## 常见问题

### Q1: 启动多个实例后，浏览器访问显示不同的工作流？
**A:** 这是正常的！每个n8n实例有独立的数据库。你需要在每个实例中分别导入和激活工作流。

### Q2: 如何确认所有实例都正常运行？
**A:** 测试脚本会自动检查：
```bash
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --concurrent 1 --requests 5
```
查看"端口负载分布"，确保每个端口都有请求处理。

### Q3: 内存不够怎么办？
**A:** 减少实例数量。每个n8n实例大约占用200-500MB内存。你有16GB内存，运行5-8个实例应该没问题。

### Q4: CPU使用率100%正常吗？
**A:** 在高并发测试时达到80-100%是正常的，说明充分利用了系统资源。如果持续100%且系统卡顿，可以减少实例数量。

### Q5: 测试结果不理想怎么办？
**A:** 检查以下几点：
1. Mock API服务器是否运行正常（`python mock_api_server.py`）
2. 每个n8n实例的工作流是否都已激活
3. 查看日志文件：`n8n_logs\n8n_port_5678.log`

## 性能调优建议

### 1. 数据库优化（如果使用PostgreSQL）
每个n8n实例可以共享同一个数据库，但需要配置连接池。

### 2. 工作流优化
- 减少不必要的HTTP请求节点
- 使用缓存机制
- 优化AI调用（批量处理）

### 3. 系统资源监控
```bash
# 监控CPU和内存
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --concurrent 20 --requests 100
```
观察系统资源使用情况，找到最佳实例数量。

## 对比测试示例

### 测试1：单实例 vs 多实例
```bash
# 单实例测试
python test_concurrent_workflow.py --scalability --save single_instance.json

# 多实例测试（5个）
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --save multi_instance.json
```

### 测试2：不同实例数量对比
```bash
# 3个实例
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 --scalability --save result_3ports.json

# 5个实例
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --save result_5ports.json

# 10个实例
python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 5683 5684 5685 5686 5687 --scalability --save result_10ports.json
```

## 生产环境建议

如果测试结果满意，考虑以下生产部署方案：

1. **使用进程管理器（PM2）**
   ```bash
   npm install -g pm2
   pm2 start n8n --name n8n-5678 -- start --port 5678
   pm2 start n8n --name n8n-5679 -- start --port 5679
   pm2 save
   ```

2. **使用Nginx负载均衡**
   配置Nginx将请求分发到多个n8n实例

3. **使用Docker Compose**
   更容易管理多个实例

4. **云端部署**
   使用n8n官方云服务或自建Kubernetes集群

## 总结

通过多端口方案，你可以在本地Windows环境下实现：
- ✅ 真正的并发处理（非排队）
- ✅ 线性扩展的吞吐量
- ✅ 更真实的性能测试数据
- ✅ 验证生产环境的可行性

祝测试顺利！
