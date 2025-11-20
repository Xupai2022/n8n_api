#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
测试n8n实例是否配置完成
"""
import requests
import sys

PORTS = [5678, 5679, 5680, 5681, 5682]
WEBHOOK_PATH = "/webhook/mss-webhook"
TEST_UUID = "alert-1762433472-1eebac4119aa10"

print("=" * 70)
print("N8N多实例配置检查")
print("=" * 70)
print()

all_ready = True

for port in PORTS:
    print(f"检查端口 {port}...")

    # 检查端口是否可访问
    try:
        response = requests.get(f"http://localhost:{port}", timeout=5)
        if response.status_code == 200:
            print(f"  [OK] 端口可访问")
        else:
            print(f"  [ERROR] 端口响应异常: HTTP {response.status_code}")
            all_ready = False
            continue
    except Exception as e:
        print(f"  [ERROR] 端口无法访问: {e}")
        all_ready = False
        continue

    # 测试Webhook
    webhook_url = f"http://localhost:{port}{WEBHOOK_PATH}"
    try:
        response = requests.post(
            webhook_url,
            json={"uuId": TEST_UUID},
            headers={"Content-Type": "application/json"},
            timeout=10
        )

        if response.status_code == 200:
            print(f"  [OK] Webhook工作正常")
            print(f"    URL: {webhook_url}")
        elif response.status_code == 404:
            print(f"  [ERROR] Webhook未找到 (工作流可能未激活)")
            print(f"    请确保在 http://localhost:{port} 中:")
            print(f"      1. 已导入工作流")
            print(f"      2. 已激活工作流")
            all_ready = False
        else:
            print(f"  [WARNING] Webhook响应异常: HTTP {response.status_code}")
            print(f"    响应: {response.text[:100]}")

    except requests.exceptions.Timeout:
        print(f"  [WARNING] Webhook响应超时 (工作流可能正在执行)")
        print(f"    这可能是正常的，取决于工作流执行时间")

    except Exception as e:
        print(f"  [ERROR] Webhook测试失败: {e}")
        all_ready = False

    print()

print("=" * 70)
if all_ready:
    print("[SUCCESS] 所有实例配置完成，可以开始并发测试！")
    print()
    print("运行测试:")
    print("  python test_concurrent_workflow_multiport.py --ports 5678 5679 5680 5681 5682 --scalability --chart")
else:
    print("[ERROR] 部分实例配置未完成，请检查上述错误")
    print()
    print("配置步骤:")
    print("  1. 在每个端口创建不同的账号")
    print("  2. 导入工作流 (mss工作流.json)")
    print("  3. 激活工作流")
    print()
    print("详细指南: 多实例配置指南.md")

print("=" * 70)
