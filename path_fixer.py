#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
路径修复工具API - 修复用户输入的Windows路径，使其JSON安全
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import re

app = Flask(__name__)
CORS(app)

@app.route('/api/fix-path', methods=['POST'])
def fix_path():
    """
    修复用户输入的路径，使其可以安全地在JSON中使用
    """
    try:
        # 获取原始请求数据（可能是格式错误的JSON）
        raw_data = request.get_data(as_text=True)
        print(f"[DEBUG] 原始请求数据: {raw_data}")

        # 方法1：尝试解析JSON
        try:
            data = request.get_json()
            if data and 'file_path' in data:
                file_path = data['file_path']
                print(f"[DEBUG] JSON解析成功，路径: {file_path}")
            else:
                return jsonify({
                    "success": False,
                    "error": "Missing file_path parameter",
                    "message": "缺少file_path参数"
                }), 400
        except Exception as json_error:
            print(f"[DEBUG] JSON解析失败: {json_error}")

            # 方法2：手动从原始数据中提取路径
            # 支持多种格式：
            # 1. {"file_path": "D:\\Users\\User\\Desktop\\file.txt"}
            # 2. D:\Users\User\Desktop\file.txt (直接字符串)

            # 尝试JSON格式提取
            match = re.search(r'"file_path"\s*:\s*"([^"]*)"', raw_data, re.IGNORECASE | re.DOTALL)
            if match:
                file_path = match.group(1)
                print(f"[DEBUG] 正则提取路径: {file_path}")
            else:
                # 如果不是JSON格式，假设整个请求体就是路径
                file_path = raw_data.strip().strip('"\'')
                print(f"[DEBUG] 直接使用请求体作为路径: {file_path}")

        if not file_path:
            return jsonify({
                "success": False,
                "error": "No path found",
                "message": "未找到路径信息"
            }), 400

        # 修复路径
        original_path = file_path
        fixed_path = file_path.replace('\\', '\\\\')

        # 构建修复后的JSON
        fixed_json = json.dumps({"file_path": fixed_path}, ensure_ascii=False, indent=2)

        print(f"[DEBUG] 原始路径: {original_path}")
        print(f"[DEBUG] 修复后路径: {fixed_path}")
        print(f"[DEBUG] 修复后JSON: {fixed_json}")

        return jsonify({
            "success": True,
            "message": "路径修复成功",
            "original_path": original_path,
            "fixed_path": fixed_path,
            "fixed_json": fixed_json,
            "usage_note": "您现在可以使用修复后的JSON调用文件读取API"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Path fix failed",
            "message": f"路径修复失败: {str(e)}"
        }), 500

@app.route('/api/test-file-read', methods=['POST'])
def test_file_read_with_fixed_path():
    """
    使用修复后的路径直接测试文件读取
    """
    try:
        # 修复路径
        raw_data = request.get_data(as_text=True)

        # 提取路径
        try:
            data = request.get_json()
            if data and 'file_path' in data:
                file_path = data['file_path']
            else:
                return jsonify({
                    "success": False,
                    "error": "Missing file_path parameter"
                }), 400
        except:
            import re
            match = re.search(r'"file_path"\s*:\s*"([^"]*)"', raw_data, re.IGNORECASE | re.DOTALL)
            if match:
                file_path = match.group(1)
            else:
                file_path = raw_data.strip().strip('"\'')

        # 修复路径
        fixed_path = file_path.replace('\\', '\\\\')

        # 测试文件读取
        import os
        if os.path.exists(fixed_path):
            with open(fixed_path, 'r', encoding='utf-8') as f:
                content = f.read()

            return jsonify({
                "success": True,
                "message": "文件读取成功",
                "original_input": file_path,
                "fixed_path": fixed_path,
                "file_size": len(content),
                "file_preview": content[:200] + "..." if len(content) > 200 else content
            })
        else:
            return jsonify({
                "success": False,
                "error": "File not found",
                "message": f"文件 {fixed_path} 不存在",
                "original_input": file_path,
                "fixed_path": fixed_path
            }), 404

    except Exception as e:
        return jsonify({
            "success": False,
            "error": "Test failed",
            "message": f"测试失败: {str(e)}"
        }), 500

@app.route('/', methods=['GET'])
def index():
    """API文档"""
    return jsonify({
        "name": "路径修复工具API",
        "version": "1.0.0",
        "description": "修复用户输入的Windows路径，使其可以安全地在JSON中使用",
        "endpoints": {
            "/api/fix-path": {
                "method": "POST",
                "description": "修复路径格式",
                "examples": {
                    "json_input": '{"file_path": "D:\\\\Users\\\\User\\\\Desktop\\\\file.txt"}',
                    "string_input": 'D:\\Users\\User\\Desktop\\file.txt',
                    "fixed_output": {
                        "original_path": "D:\\Users\\User\\Desktop\\file.txt",
                        "fixed_path": "D:\\\\Users\\\\User\\\\Desktop\\\\file.txt"
                    }
                }
            },
            "/api/test-file-read": {
                "method": "POST",
                "description": "使用修复后的路径测试文件读取"
            }
        },
        "usage": [
            "1. 发送用户输入的路径到 /api/fix-path",
            "2. 获取修复后的JSON",
            "3. 使用修复后的JSON调用文件读取API"
        ]
    })

if __name__ == '__main__':
    print("启动路径修复工具API...")
    print("服务地址: http://localhost:5001")
    print("API文档: http://localhost:5001")
    print("\n使用示例:")
    print('curl -X POST http://localhost:5001/api/fix-path -d "D:\\\\Users\\\\User\\\\Desktop\\\\n8n_api\\\\mining_script.py"')
    app.run(host='0.0.0.0', port=5001, debug=True)