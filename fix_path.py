#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
路径修复工具 - 修复用户输入的Windows路径格式
"""

def fix_path_for_json(user_path):
    """
    将用户输入的路径转换为JSON安全的格式
    """
    # 将单反斜杠替换为双反斜杠
    fixed_path = user_path.replace('\\', '\\\\')
    return fixed_path

def test_path_fixing():
    """测试路径修复功能"""
    user_input = "D:\\Users\\User\\Desktop\\n8n_api\\mining_script.py"

    print(f"原始用户输入: {user_input}")

    fixed = fix_path_for_json(user_input)
    print(f"修复后的路径: {fixed}")

    # 生成JSON请求格式
    import json
    request_data = {"file_path": fixed}
    json_request = json.dumps(request_data, ensure_ascii=False, indent=2)

    print("\n可用于API请求的JSON:")
    print(json_request)

if __name__ == "__main__":
    test_path_fixing()