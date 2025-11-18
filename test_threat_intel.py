#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json

# 加载威胁情报数据
with open('threat_intelligence.json', 'r', encoding='utf-8') as f:
    threat_intelligence = json.load(f)

# 检查特定MD5
md5_hash = "4CDBED55709AE31F4FA3203F4F321CCD"
print(f"检查MD5: {md5_hash}")
print(f"威胁情报库中的键: {list(threat_intelligence.keys())}")
print(f"MD5是否存在: {md5_hash in threat_intelligence}")

if md5_hash in threat_intelligence:
    threat_info = threat_intelligence[md5_hash]
    result = threat_info.get("result", "未知")
    print(f"结果: {result}")
else:
    print("MD5不在威胁情报库中")

# 检查大小写问题
md5_lower = md5_hash.lower()
print(f"\n检查小写MD5: {md5_lower}")
print(f"小写MD5是否存在: {md5_lower in threat_intelligence}")