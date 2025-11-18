from flask import Flask, request, jsonify
from flask_cors import CORS
import uuid
import json
import os
from datetime import datetime

app = Flask(__name__)

# 配置CORS以支持n8n调用
CORS(app, origins=['*', 'http://localhost:5678', 'http://127.0.0.1:5678'],
     methods=['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
     allow_headers=['Content-Type', 'Authorization', 'X-Requested-With'])

def load_json_data(filename):
    """加载JSON数据文件"""
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"警告: 文件 {filename} 不存在，返回空字典")
        return {}
    except json.JSONDecodeError as e:
        print(f"错误: 文件 {filename} JSON格式错误: {e}")
        return {}
    except Exception as e:
        print(f"错误: 加载文件 {filename} 失败: {e}")
        return {}

def save_json_data(data, filename):
    """保存数据到JSON文件"""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"错误: 保存文件 {filename} 失败: {e}")
        return False

# 从文件加载数据
data_store = load_json_data('data_store.json')

# 从文件加载威胁情报数据
threat_intelligence = load_json_data('threat_intelligence.json')

# 强制重新加载威胁情报数据（确保获取最新数据）
def reload_threat_intelligence():
    global threat_intelligence
    threat_intelligence = load_json_data('threat_intelligence.json')
    print(f"[DEBUG] 重新加载威胁情报数据，共加载 {len(threat_intelligence)} 条记录")
    # 打印特定MD5的结果用于调试
    test_md5 = "4CDBED55709AE31F4FA3203F4F321CCD"
    if test_md5 in threat_intelligence:
        print(f"[DEBUG] MD5 {test_md5} 的结果: {threat_intelligence[test_md5].get('result', '未知')}")
    else:
        print(f"[DEBUG] MD5 {test_md5} 不在威胁情报库中")

# 重新加载数据存储
def reload_data_store():
    global data_store
    data_store = load_json_data('data_store.json')
    print(f"[DEBUG] 重新加载数据存储，共加载 {len(data_store)} 条记录")

# 启动时重新加载
reload_threat_intelligence()

# 工单存储字典
ticket_store = {}

# 误报记录存储字典
false_positive_store = {}

import re

@app.route('/api/threat-intelligence/<alert_id>', methods=['GET', 'OPTIONS'])
def get_threat_intelligence(alert_id):
    """
    获取威胁情报数据API
    支持从data_store中查找告警数据并增强威胁情报信息
    """
    # 处理OPTIONS请求（CORS预检）
    if request.method == 'OPTIONS':
        return '', 200

    print(f"[DEBUG] 收到威胁情报查询请求: {alert_id}")

    # 从data_store中查找告警数据
    if alert_id not in data_store:
        print(f"[DEBUG] 告警ID {alert_id} 不在data_store中")
        return jsonify({
            "success": False,
            "error": "Alert not found",
            "message": f"告警 {alert_id} 未找到"
        }), 404

    alert_data = data_store[alert_id].copy()
    print(f"[DEBUG] 找到告警数据，文件MD5: {alert_data.get('fileMd5', 'N/A')}")

    # 增强威胁情报信息
    file_md5 = alert_data.get('fileMd5', '')
    if file_md5 and file_md5 in threat_intelligence:
        ti_data = threat_intelligence[file_md5]
        print(f"[DEBUG] 找到威胁情报数据: {ti_data.get('result', '未知')}")

        # 合并威胁情报数据到告警数据
        alert_data.update({
            "threat_intelligence_result": ti_data.get('result', '未知'),
            "tiTag": ti_data.get('tag', ''),
            "tiType": ti_data.get('type', ''),
            "tiIntelligence": ti_data.get('intelligence', ''),
            "data_source": "data_store"
        })

    # 添加额外的增强信息
    alert_data.update({
        "success": True,
        "message": f"通过fileMd5方法找到威胁情报（未知），返回告警数据",
        "query_method": "fileMd5"
    })

    print(f"[DEBUG] 返回增强的威胁情报数据")
    return jsonify(alert_data), 200

@app.route('/api/file/read', methods=['POST', 'OPTIONS'])
def read_file_from_path():
    """
    从指定文件路径读取文件的API
    接收文件路径参数，读取文件内容并返回
    """
    # 处理OPTIONS请求（CORS预检）
    if request.method == 'OPTIONS':
        return '', 200

    # 添加调试信息
    print(f"[DEBUG] 收到文件读取请求")

    try:
        data = request.get_json()
        print(f"[DEBUG] 请求数据: {data}")

        if not data:
            print(f"[DEBUG] 请求数据为空")
            return jsonify({
                "success": False,
                "error": "No data provided",
                "message": "请提供文件路径"
            }), 400

        file_path = data.get("file_path", "")

    except Exception as json_error:
        # JSON解析失败，可能是由于路径中的转义字符问题
        print(f"[DEBUG] JSON解析失败: {json_error}")

        # 尝试从原始请求体中手动解析路径
        raw_data = request.get_data(as_text=True)
        print(f"[DEBUG] 原始请求体: {raw_data}")

        # 尝试修复常见的JSON转义问题
        try:
            # 查找 file_path 的值
            match = re.search(r'"file_path"\s*:\s*"([^"]*)"', raw_data)
            if match:
                file_path = match.group(1)
                print(f"[DEBUG] 手动提取的路径: {file_path}")

                # 修复路径中的常见问题
                file_path = file_path.replace('\\', '\\\\')
                print(f"[DEBUG] 修复后的路径: {file_path}")
            else:
                return jsonify({
                    "success": False,
                    "error": "Invalid JSON format",
                    "message": f"JSON格式错误: {json_error}"
                }), 400
        except Exception as manual_parse_error:
            return jsonify({
                "success": False,
                "error": "JSON parsing failed",
                "message": f"JSON解析失败: {json_error}, 手动解析也失败: {manual_parse_error}"
            }), 400

    # 检查file_path是否为空
    if not file_path:
        return jsonify({
            "success": False,
            "error": "Missing file_path",
            "message": "缺少file_path参数"
        }), 400

    # 处理路径格式，支持Windows反斜杠路径
    print(f"[DEBUG] 原始路径: {file_path}")

    # 改进的路径处理逻辑
    processed_path = file_path

    # 1. 处理JSON中转义的路径：将双反斜杠替换为单反斜杠
    processed_path = processed_path.replace('\\\\', '\\')

    # 2. 处理可能的换行符问题（当用户输入包含 \n 时）
    processed_path = processed_path.replace('\n', '\\n')

    # 3. 处理可能的制表符问题（当用户输入包含 \t 时）
    processed_path = processed_path.replace('\t', '\\t')

    # 4. 处理可能的其他转义字符
    processed_path = processed_path.replace('\r', '\\r')

    print(f"[DEBUG] 处理后路径: {processed_path}")

    # 移除安全限制，允许访问任意路径的文件
    import os
    absolute_file_path = os.path.abspath(processed_path)
    print(f"[DEBUG] 绝对路径: {absolute_file_path}")

    # 检查文件是否存在
    if not os.path.exists(absolute_file_path):
        return jsonify({
            "success": False,
            "error": "File not found",
            "message": f"文件 {file_path} 不存在"
        }), 404

    # 检查是否为文件
    if not os.path.isfile(absolute_file_path):
        return jsonify({
            "success": False,
            "error": "Not a file",
            "message": f"{file_path} 不是一个文件"
        }), 400

    # 读取文件内容
    try:
        with open(absolute_file_path, 'r', encoding='utf-8') as f:
            file_content = f.read()
    except UnicodeDecodeError:
        # 如果UTF-8解码失败，尝试其他编码
        try:
            with open(absolute_file_path, 'r', encoding='gbk') as f:
                file_content = f.read()
        except:
            # 如果还是失败，读取二进制内容并转义
            with open(absolute_file_path, 'rb') as f:
                file_content = f.read()
            file_content = str(file_content)

    # 获取文件信息
    file_stat = os.stat(absolute_file_path)
    file_info = {
        "name": os.path.basename(absolute_file_path),
        "path": absolute_file_path,
        "size": file_stat.st_size,
        "modified_time": datetime.fromtimestamp(file_stat.st_mtime).isoformat(),
        "extension": os.path.splitext(absolute_file_path)[1],
        "content_type": "text/plain" if os.path.splitext(absolute_file_path)[1] in ['.py', '.txt', '.json', '.md'] else "unknown"
    }

    return jsonify({
        "success": True,
        "message": f"成功读取文件 {file_path}",
        "file_info": file_info,
        "file_content": file_content,
        "content_length": len(file_content),
        "timestamp": datetime.now().isoformat()
    }), 200

@app.route('/api/reload', methods=['POST'])
def reload_data():
    """重新加载所有数据文件"""
    try:
        reload_data_store()
        reload_threat_intelligence()
        return jsonify({
            "success": True,
            "message": "数据重新加载成功",
            "data_store_count": len(data_store),
            "threat_intelligence_count": len(threat_intelligence)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "message": "数据重新加载失败",
            "error": str(e)
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查API"""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "data_store_count": len(data_store),
        "threat_intelligence_count": len(threat_intelligence),
        "version": "101"
    })

if __name__ == '__main__':
    print("启动N8N API模拟服务器...")
    print("服务地址: http://localhost:5000")
    print("API文档: http://localhost:5000")
    print("健康检查: http://localhost:5000/api/health")
    print("示例查询: http://localhost:5000/api/data/550e8400-e29b-41d4-a716-446655440000")
    print("\n按 Ctrl+C 停止服务器")
    app.run(host='0.0.0.0', port=5000, debug=True)