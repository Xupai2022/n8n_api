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

# ========== 禁用 HTTP 缓存 ==========
@app.after_request
def disable_cache(response):
    """完全禁用 HTTP 缓存，确保每次请求都是最新数据"""
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0, post-check=0, pre-check=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    response.headers['X-Cache-Status'] = 'DISABLED'
    return response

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

# ========== 禁用缓存配置 ==========
# 完全禁用数据缓存，每次请求都从文件重新加载
# 这确保了测试的真实性，避免缓存影响性能测试结果
NO_CACHE_MODE = True  # 设置为 True 以禁用所有缓存
print(f"[CACHE] 缓存模式: {'禁用 - 每次请求重新加载数据' if NO_CACHE_MODE else '启用 - 使用内存缓存'}")

# 仅用于兼容性，实际使用时会重新加载
data_store = {}
threat_intelligence = {}

def load_data_store_data():
    """获取数据存储（无缓存模式下每次重新加载）"""
    if NO_CACHE_MODE:
        fresh_data = load_json_data('data_store.json')
        print(f"[NO-CACHE] 从文件重新加载 data_store，共 {len(fresh_data)} 条记录")
        return fresh_data
    else:
        global data_store
        if not data_store:
            data_store = load_json_data('data_store.json')
        return data_store

def load_threat_intelligence_data():
    """获取威胁情报（无缓存模式下每次重新加载）"""
    if NO_CACHE_MODE:
        fresh_data = load_json_data('threat_intelligence.json')
        print(f"[NO-CACHE] 从文件重新加载 threat_intelligence，共 {len(fresh_data)} 条记录")
        return fresh_data
    else:
        global threat_intelligence
        if not threat_intelligence:
            threat_intelligence = load_json_data('threat_intelligence.json')
        return threat_intelligence

# 工单存储字典
ticket_store = {}

# 误报记录存储字典
false_positive_store = {}

import re

@app.route('/api/threat-intelligence/<alert_id>', methods=['GET'])
def get_threat_intelligence(alert_id):
    """
    情报查询API - 根据告警ID查找威胁情报
    根据proofType字段决定查询策略：
    - processChain: 从processChain中提取MD5
    - ["virus","file"]: 直接使用fileMd5字段
    """
    try:
        # 基本ID验证
        if not alert_id or len(alert_id.strip()) == 0:
            return jsonify({
                "success": False,
                "error": "Invalid alert ID",
                "message": "告警ID不能为空"
            }), 400

        # 从data_store中查找告警数据（无缓存模式）
        data_store = load_data_store_data()
        if alert_id not in data_store:
            return jsonify({
                "success": False,
                "error": "Alert not found",
                "message": f"告警 {alert_id} 不存在"
            }), 404

        alert_data = data_store[alert_id]

        # 获取proofType字段
        proof_type = alert_data.get("proofType", "")
        print(f"[DEBUG] 告警 {alert_id} 的proofType: {proof_type}")

        # 根据proofType决定查询策略
        md5_matches = []
        query_method = ""

        if proof_type == "[\"processChain\"]" or "processChain" in proof_type:
            # 策略1: 从processChain中提取MD5
            query_method = "processChain"
            if "processChain" not in alert_data:
                return jsonify({
                    "success": False,
                    "error": "No processChain found",
                    "message": "proofType为processChain但告警数据中未找到processChain字段"
                }), 404

            process_chain_str = alert_data["processChain"]

            # 使用正则表达式提取所有MD5值
            md5_pattern = r'"md5":"([a-f0-9]{32})"'
            md5_matches = re.findall(md5_pattern, process_chain_str)

            print(f"[DEBUG] 从processChain中提取到 {len(md5_matches)} 个MD5值: {md5_matches}")

        elif proof_type == "[\"virus\",\"file\"]" or ("virus" in proof_type and "file" in proof_type):
            # 策略2: 直接使用fileMd5字段
            query_method = "fileMd5"
            file_md5 = alert_data.get("fileMd5", "")

            if not file_md5:
                return jsonify({
                    "success": False,
                    "error": "No fileMd5 found",
                    "message": "proofType为[\"virus\",\"file\"]但告警数据中未找到fileMd5字段"
                }), 404

            md5_matches = [file_md5]
            print(f"[DEBUG] 从fileMd5字段获取到MD5值: {file_md5}")

        else:
            return jsonify({
                "success": False,
                "error": "Unsupported proofType",
                "message": f"不支持的proofType: {proof_type}，支持的类型: processChain, [\"virus\",\"file\"]"
            }), 400

        # 验证是否找到MD5值
        if not md5_matches:
            return jsonify({
                "success": False,
                "error": "No MD5 found",
                "message": f"使用{query_method}方法未找到MD5值"
            }), 404

        # 遍历MD5值，查询威胁情报（无缓存模式）
        threat_intelligence = load_threat_intelligence_data()
        found_threats = []
        checked_md5s = []

        for md5_hash in md5_matches:
            checked_md5s.append(md5_hash)

            # 查询威胁情报字典
            if md5_hash in threat_intelligence:
                threat_info = threat_intelligence[md5_hash]
                result = threat_info.get("result", "未知")
                print(f"[DEBUG] MD5 {md5_hash} 的结果: {result}")

                # 添加到找到的威胁情报列表
                found_threats.append({
                    "md5": md5_hash,
                    "result": result,
                    "threat_info": threat_info
                })
            else:
                # 如果在威胁情报字典中找不到这个MD5，跳过
                print(f"[DEBUG] MD5 {md5_hash} 不在威胁情报字典中，跳过")
                continue

        if found_threats:
            # 检查是否有恶意威胁情报
            malicious_threat = None
            for threat in found_threats:
                if threat["result"] == "恶意":
                    malicious_threat = threat["threat_info"]
                    break

            if malicious_threat:
                # 找到恶意威胁情报，返回恶意结果
                response_data = {
                    "success": True,
                    "alert_id": alert_id,
                    "message": f"通过{query_method}方法找到恶意威胁情报",
                    "query_method": query_method,
                    "proof_type": proof_type,
                    "checked_md5s": checked_md5s,
                    "malicious_md5": malicious_threat.get("md5", "")
                }
                # 将威胁情报的所有字段展开到根级别
                response_data.update(malicious_threat)
                return jsonify(response_data)
            else:
                # 找到威胁情报但不是恶意的
                first_threat = found_threats[0]["threat_info"]

                # 如果是["virus","file"]类型且结果为"未知"，则返回告警数据
                if proof_type == "[\"virus\",\"file\"]" or ("virus" in proof_type and "file" in proof_type):
                    if first_threat.get("result", "未知") == "未知":
                        # 返回告警数据
                        response_data = {
                            "success": True,
                            "alert_id": alert_id,
                            "message": "通过fileMd5方法找到威胁情报（未知），返回告警数据",
                            "query_method": query_method,
                            "proof_type": proof_type,
                            "checked_md5s": checked_md5s,
                            "threat_intelligence_result": "未知",
                            "data_source": "data_store",
                            "result": "未知"
                        }
                        # 返回告警数据
                        response_data.update(alert_data)
                        return jsonify(response_data)

                # 其他情况返回威胁情报数据
                response_data = {
                    "success": True,
                    "alert_id": alert_id,
                    "message": f"通过{query_method}方法找到威胁情报",
                    "query_method": query_method,
                    "proof_type": proof_type,
                    "checked_md5s": checked_md5s,
                    "found_md5": first_threat.get("md5", "")
                }
                # 将威胁情报的所有字段展开到根级别
                response_data.update(first_threat)
                return jsonify(response_data)
        else:
            # 没有找到任何威胁情报
            return jsonify({
                "success": False,
                "alert_id": alert_id,
                "error": "No threat intelligence found",
                "message": f"通过{query_method}方法未找到任何威胁情报",
                "query_method": query_method,
                "proof_type": proof_type,
                "checked_md5s": checked_md5s
            }), 404

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "查询威胁情报失败"
        }), 500

@app.route('/api/ticket', methods=['POST'])
def create_ticket():
    """
    创建工单的接口 - 支持多种字段格式
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "error": "No data provided",
                "message": "请提供工单数据"
            }), 400

        # 生成工单ID
        ticket_id = f"TK{datetime.now().strftime('%Y%m%d%H%M%S')}{str(uuid.uuid4())[:8].upper()}"

        # 支持两种字段格式
        # 格式1: 原有的5字段格式
        # 格式2: 用户提供的详细分析格式
        if "alert_id" in data and "alert_name" in data:
            # 原有格式
            format_type = "standard"
        elif "uuId" in data and "conclusion" in data:
            # 用户提供的格式
            format_type = "detailed"
        else:
            return jsonify({
                "success": False,
                "error": "Unsupported data format",
                "message": "请使用支持的格式：标准格式(alert_id, alert_name等)或详细分析格式(uuId, conclusion等)",
                "supported_formats": {
                    "standard": ["alert_id", "alert_name", "threat_level", "ai_judgement", "urgency"],
                    "detailed": ["uuId", "conclusion", "analysis_reason", "chain", "response_suggestions"]
                }
            }), 400

        # 字段现在是可选的，不强制要求所有字段
        print(f"[DEBUG] 收到{format_type}格式的工单数据: {list(data.keys())}")

        # 根据格式类型创建工单数据
        if format_type == "standard":
            ticket_data = {
                "ticket_id": ticket_id,
                "status": "已提交",
                "created_time": datetime.now().isoformat(),
                # 基本字段使用提供的值，缺失的使用默认值
                "alert_id": data.get("alert_id", ""),
                "alert_name": data.get("alert_name", "未知告警"),
                "threat_level": data.get("threat_level", "medium"),
                "ai_judgement": data.get("ai_judgement", "系统分析中..."),
                "urgency": data.get("urgency", "medium"),
                "assigned_to": "服务经理",
                "department": "安全运维部",
                "priority": "high" if data.get("urgency") == "critical" else "medium",
                "estimated_resolution": "24小时内",
                "format_type": "standard",
                "contact": {
                    "phone": "400-888-XXXX",
                    "email": "security@company.com"
                },
                "metadata": {
                    "source": "n8n_api_test",
                    "created_by": "ai_judgment_system",
                    "environment": "development"
                }
            }
        else:
            # 详细分析格式
            # 从conclusion提取威胁等级
            conclusion = data.get("conclusion", "").lower()
            if "攻击" in conclusion or "attack" in conclusion:
                threat_level = "high"
                priority = "high"
                urgency = "critical"
            elif "威胁" in conclusion or "threat" in conclusion:
                threat_level = "medium"
                priority = "medium"
                urgency = "high"
            else:
                threat_level = "low"
                priority = "low"
                urgency = "medium"

            ticket_data = {
                "ticket_id": ticket_id,
                "status": "已提交",
                "created_time": datetime.now().isoformat(),
                # 所有字段都是可选的，缺失的使用默认值
                "alert_id": data.get("uuId", ""),
                "alert_name": data.get("conclusion", "安全告警"),
                "threat_level": threat_level,
                "ai_judgement": data.get("analysis_reason", "系统分析中..."),
                "urgency": urgency,
                "attack_chain": data.get("chain", "攻击流程分析中..."),
                "response_suggestions": data.get("response_suggestions", "建议立即隔离并调查相关系统"),
                "assigned_to": "服务经理",
                "department": "安全运维部",
                "priority": priority,
                "estimated_resolution": "12小时内" if urgency == "critical" else "24小时内",
                "format_type": "detailed_security_analysis",
                "contact": {
                    "phone": "400-888-XXXX",
                    "email": "security@company.com"
                },
                "metadata": {
                    "source": "n8n_api_test",
                    "created_by": "ai_security_analysis_system",
                    "environment": "development",
                    "analysis_type": "detailed_security_report"
                }
            }

        # 存储工单
        ticket_store[ticket_id] = ticket_data

        return jsonify({
            "success": True,
            "message": "工单提交成功",
            "ticket_id": ticket_id,
            "ticket_data": ticket_data,
            "status": "pending_manager_assignment",
            "format_type": format_type,
            "next_steps": [
                "工单已分配给服务经理",
                "服务经理将进行安全分析",
                "预计处理时间: " + ticket_data["estimated_resolution"]
            ]
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "工单创建失败"
        }), 500

@app.route('/api/ticket/<ticket_id>', methods=['GET'])
def get_ticket_status(ticket_id):
    """
    查询工单状态的接口
    """
    try:
        if ticket_id in ticket_store:
            return jsonify({
                "success": True,
                "ticket_data": ticket_store[ticket_id],
                "message": "工单查询成功"
            })
        else:
            return jsonify({
                "success": False,
                "error": "Ticket not found",
                "message": f"工单 {ticket_id} 不存在"
            }), 404

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "查询工单失败"
        }), 500

@app.route('/api/tickets', methods=['GET'])
def list_tickets():
    """
    获取所有工单列表的接口
    """
    try:
        return jsonify({
            "success": True,
            "count": len(ticket_store),
            "tickets": ticket_store,
            "message": "工单列表获取成功"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "获取工单列表失败"
        }), 500

@app.route('/api/data/<data_id>', methods=['GET'])
def get_data_by_id(data_id):
    """
    根据ID查询JSON数据的接口（支持任意格式的ID）
    """
    try:
        # 基本ID验证（检查是否为空）
        if not data_id or len(data_id.strip()) == 0:
            return jsonify({
                "success": False,
                "error": "Invalid ID",
                "message": "ID不能为空"
            }), 400

        # 查找数据（无缓存模式）
        data_store = load_data_store_data()
        if data_id in data_store:
            return jsonify({
                "success": True,
                "data": data_store[data_id],
                "message": "数据查询成功"
            })
        else:
            # 如果没有找到对应的数据，返回示例JSON结构
            sample_data = {
                "id": data_id,
                "name": "示例数据",
                "description": "这是一个示例JSON数据结构，您可以后续替换为实际数据",
                "timestamp": datetime.now().isoformat(),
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
            }
            return jsonify({
                "success": True,
                "data": sample_data,
                "message": "返回示例数据结构"
            })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "服务器内部错误"
        }), 500


@app.route('/api/data', methods=['POST'])
def create_data():
    """
    创建数据的接口（可选，用于测试）
    """
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "error": "No data provided",
                "message": "请提供JSON数据"
            }), 400

        # 生成新的UUID
        new_uuid = str(uuid.uuid4())

        # 添加时间戳
        data['created_at'] = datetime.now().isoformat()
        data['uuid'] = new_uuid

        # 存储数据（注意：无缓存模式下，动态创建的数据不会持久化）
        if NO_CACHE_MODE:
            print(f"[NO-CACHE WARNING] 新数据 {new_uuid} 仅在内存中，不会持久化到文件")

        # 临时存储在内存（重启后丢失）
        global data_store
        data_store[new_uuid] = data

        return jsonify({
            "success": True,
            "uuid": new_uuid,
            "data": data,
            "message": "数据创建成功（仅内存，无缓存模式下不持久化）" if NO_CACHE_MODE else "数据创建成功"
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "创建数据失败"
        }), 500

@app.route('/api/data', methods=['GET'])
def list_all_data():
    """
    列出所有数据的接口（可选，用于查看）
    """
    data_store = load_data_store_data()
    return jsonify({
        "success": True,
        "count": len(data_store),
        "data": data_store,
        "message": "所有数据列表"
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """
    健康检查接口
    """
    return jsonify({
        "success": True,
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "message": "API服务运行正常"
    })

@app.route('/api/debug/threat-intelligence', methods=['GET'])
def debug_threat_intelligence():
    """
    调试威胁情报加载情况
    """
    threat_intelligence = load_threat_intelligence_data()
    md5_to_check = "4CDBED55709AE31F4FA3203F4F321CCD"
    return jsonify({
        "success": True,
        "cache_mode": "DISABLED" if NO_CACHE_MODE else "ENABLED",
        "threat_intelligence_keys": list(threat_intelligence.keys()),
        "md5_exists": md5_to_check in threat_intelligence,
        "md5_result": threat_intelligence.get(md5_to_check, {}).get("result", "未找到") if md5_to_check in threat_intelligence else "未找到",
        "md5_data": threat_intelligence.get(md5_to_check, "不存在")
    })

@app.route('/api/file/read', methods=['POST', 'OPTIONS'])
def read_file_from_path():
    """
    从指定文件路径读取文件的API
    接收文件路径和uuId参数，读取文件内容并返回
    """
    # 处理OPTIONS请求（CORS预检）
    if request.method == 'OPTIONS':
        return '', 200

    # 添加调试信息
    print(f"[DEBUG] 收到文件读取请求")
    print(f"[DEBUG] 请求方法: {request.method}")
    print(f"[DEBUG] 请求头: {dict(request.headers)}")
    print(f"[DEBUG] 请求IP: {request.remote_addr}")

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
        uu_id = data.get("uuId", "")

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
            "uuId": uu_id,
            "file_info": file_info,
            "file_content": file_content,
            "content_length": len(file_content),
            "timestamp": datetime.now().isoformat()
        })

    except Exception as e:
        # JSON解析失败，可能是由于路径中的转义字符问题
        print(f"[DEBUG] 请求处理失败: {e}")

        # 尝试从原始请求体中手动解析路径
        try:
            raw_data = request.get_data(as_text=True)
            print(f"[DEBUG] 原始请求体: {raw_data}")

            # 尝试修复常见的JSON转义问题
            import re
            # 查找 file_path 和 uuId 的值
            file_path_match = re.search(r'"file_path"\s*:\s*"([^"]*)"', raw_data)
            uuid_match = re.search(r'"uuId"\s*:\s*"([^"]*)"', raw_data)

            if file_path_match:
                file_path = file_path_match.group(1)
                uu_id = uuid_match.group(1) if uuid_match else ""

                print(f"[DEBUG] 手动提取的路径: {file_path}")
                print(f"[DEBUG] 手动提取的uuId: {uu_id}")

                # 修复路径中的常见问题
                file_path = file_path.replace('\\', '\\\\')  # 确保反斜杠被正确转义
                print(f"[DEBUG] 修复后的路径: {file_path}")

                # 检查file_path是否为空
                if not file_path:
                    return jsonify({
                        "success": False,
                        "error": "Missing file_path",
                        "message": "缺少file_path参数"
                    }), 400

                # 重新尝试处理文件路径
                try:
                    # 移除安全限制，允许访问任意路径的文件
                    import os
                    absolute_file_path = os.path.abspath(file_path)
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
                        "uuId": uu_id,
                        "file_info": file_info,
                        "file_content": file_content,
                        "content_length": len(file_content),
                        "timestamp": datetime.now().isoformat()
                    })

                except Exception as file_error:
                    return jsonify({
                        "success": False,
                        "error": "File processing failed",
                        "message": f"文件处理失败: {str(file_error)}"
                    }), 500
            else:
                return jsonify({
                    "success": False,
                    "error": "Invalid JSON format",
                    "message": f"JSON格式错误: {e}"
                }), 400
        except Exception as manual_parse_error:
            return jsonify({
                "success": False,
                "error": "Request processing failed",
                "message": f"请求处理失败: {e}, 手动解析也失败: {manual_parse_error}"
            }), 500

@app.route('/', methods=['GET'])
def index():
    """
    根路径，显示API使用说明
    """
    api_info = {
        "service": "N8N API 模拟服务器",
        "version": "1.0.0",
        "endpoints": {
            "GET /api/data/<id>": "根据ID查询JSON数据（支持任意格式ID）",
            "POST /api/data": "创建新的JSON数据",
            "GET /api/data": "获取所有数据列表",
            "POST /api/ticket": "创建工单（告警转工单）",
            "GET /api/ticket/<ticket_id>": "查询工单状态",
            "GET /api/tickets": "获取所有工单列表",
            "POST /api/ai-analysis": "模拟AI分析（根据UUID返回预设分析结果）",
            "GET /api/health": "健康检查"
        },
        "examples": {
            "告警查询": "GET /api/data/alert-e6332e26-79ab-41dc-801f-567480f98157",
            "创建工单": "POST /api/ticket (需要5个字段的数据字典)",
            "工单查询": "GET /api/ticket/TK20251107161441F2C00513",
            "工单列表": "GET /api/tickets",
            "AI分析": "POST /api/ai-analysis (提供uuId字段)"
        },
        "ticket_api": {
            "required_fields": [
                "alert_id",
                "alert_name",
                "threat_level",
                "ai_judgement",
                "urgency"
            ],
            "workflow": "告警 -> AI判断 -> 创建工单 -> 分配给服务经理"
        },
        "ai_analysis_api": {
            "endpoint": "POST /api/ai-analysis",
            "required_fields": ["uuId"],
            "optional_fields": ["text", "content"],
            "supported_uuids": [
                "alert-e6332e26-79ab-41dc-801f-567480f98157",
                "alert-1762433472-1eebac4119aa10"
            ],
            "description": "根据告警UUID返回预设的AI分析结果"
        }
    }
    return jsonify(api_info)

# 误报上报API
@app.route('/api/false-positive', methods=['POST'])
def report_false_positive():
    """
    接收误报上报数据并存储留痕 - 只需要输入告警ID
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "message": "请求数据不能为空",
                "error": "Invalid request: no JSON data"
            }), 400

        # 只需要告警ID
        if 'alert_id' not in data:
            return jsonify({
                "success": False,
                "message": "缺少必填字段: alert_id",
                "error": "Missing required field: alert_id"
            }), 400

        alert_id = data['alert_id']

        # 验证告警是否存在（无缓存模式）
        data_store = load_data_store_data()
        if alert_id not in data_store:
            return jsonify({
                "success": False,
                "message": f"告警 {alert_id} 不存在",
                "error": "Alert not found"
            }), 404

        # 生成误报记录ID
        false_positive_id = f"fp-{datetime.now().strftime('%Y%m%d%H%M%S')}-{str(uuid.uuid4())[:8]}"

        # 获取告警原始信息用于自动填充
        alert_data = data_store[alert_id]
        alarm_name = alert_data.get('alarmName', '未知告警')
        risk_level = alert_data.get('riskLevel', '未知')
        risk_tags = []
        try:
            risk_tags = eval(alert_data.get('riskTag', '[]'))
        except:
            risk_tags = []

        # 构建误报记录数据 - 自动填充大部分字段
        false_positive_data = {
            "false_positive_id": false_positive_id,
            "alert_id": alert_id,
            "alert_name": alarm_name,  # 自动填充告警名称
            "analyst": "N8N自动化系统",  # 自动填充
            "false_positive_type": "自动化技术误报",  # 自动填充
            "reason": f"N8N自动化系统判定告警'{alarm_name}'为技术误报",  # 自动生成
            "detailed_analysis": "基于自动化分析规则，系统判定该告警为误报",  # 自动填充
            "confidence": "medium",  # 默认值
            "impact_level": "low",  # 默认值
            "original_threat_level": risk_level,  # 从告警数据获取
            "original_risk_tags": risk_tags,  # 从告警数据获取
            "mitigation_actions": ["自动标记为误报", "加入误报规则库"],  # 自动填充
            "recommendations": ["建议优化检测规则", "更新威胁情报库"],  # 自动填充
            "related_rules": [],  # 从告警数据获取
            "false_positive_evidence": {
                "auto_classification": True,
                "classification_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                "n8n_workflow_id": "auto-false-positive-detection"
            },  # 自动填充
            "review_status": "approved",  # 自动标记为已审核
            "reviewed_by": "N8N自动化系统",  # 自动审核
            "review_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),  # 自动审核时间
            "review_comments": "自动化系统审核通过",  # 自动审核意见
            "created_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "created_timestamp": int(datetime.now().timestamp()),
            "source_system": "N8N",
            "environment": "production",
            "ticket_reference": None,
            "additional_metadata": {
                "auto_generated": True,
                "data_source": "data_store",
                "alert_risk_level": risk_level
            }
        }

        # 存储误报记录
        false_positive_store[false_positive_id] = false_positive_data

        print(f"自动误报上报: {false_positive_id}")
        print(f"告警ID: {alert_id}")
        print(f"告警名称: {alarm_name}")
        print(f"自动化处理完成")

        return jsonify({
            "success": True,
            "message": "误报自动上报成功",
            "false_positive_id": false_positive_id,
            "created_time": false_positive_data['created_time'],
            "alert_name": alarm_name,
            "auto_processed": True
        }), 201

    except Exception as e:
        return jsonify({
            "success": False,
            "message": "误报上报失败",
            "error": str(e)
        }), 500

# 查询误报记录API
@app.route('/api/false-positive/<false_positive_id>', methods=['GET'])
def get_false_positive(false_positive_id):
    """
    根据误报记录ID查询误报详情
    """
    if false_positive_id not in false_positive_store:
        return jsonify({
            "success": False,
            "message": f"误报记录 {false_positive_id} 不存在",
            "error": "False positive record not found"
        }), 404

    return jsonify({
        "success": True,
        "message": "误报记录查询成功",
        "false_positive_id": false_positive_id,
        "data": false_positive_store[false_positive_id]
    })

# 查询告警的所有误报记录API
@app.route('/api/false-positive/alert/<alert_id>', methods=['GET'])
def get_false_positives_by_alert(alert_id):
    """
    根据告警ID查询该告警的所有误报记录
    """
    # 查找该告警ID的所有误报记录
    alert_false_positives = {}
    for fp_id, fp_data in false_positive_store.items():
        if fp_data['alert_id'] == alert_id:
            alert_false_positives[fp_id] = fp_data

    return jsonify({
        "success": True,
        "message": f"告警 {alert_id} 的误报记录查询成功",
        "alert_id": alert_id,
        "count": len(alert_false_positives),
        "false_positives": alert_false_positives
    })

# 获取所有误报记录API（管理员用）
@app.route('/api/false-positive', methods=['GET'])
def get_all_false_positives():
    """
    获取所有误报记录（管理员功能）
    """
    # 支持查询参数过滤
    analyst_filter = request.args.get('analyst')
    status_filter = request.args.get('review_status')
    type_filter = request.args.get('false_positive_type')

    filtered_false_positives = false_positive_store.copy()

    # 应用过滤条件
    if analyst_filter:
        filtered_false_positives = {
            k: v for k, v in filtered_false_positives.items()
            if v.get('analyst') == analyst_filter
        }

    if status_filter:
        filtered_false_positives = {
            k: v for k, v in filtered_false_positives.items()
            if v.get('review_status') == status_filter
        }

    if type_filter:
        filtered_false_positives = {
            k: v for k, v in filtered_false_positives.items()
            if v.get('false_positive_type') == type_filter
        }

    return jsonify({
        "success": True,
        "message": "误报记录查询成功",
        "total_count": len(false_positive_store),
        "filtered_count": len(filtered_false_positives),
        "filters": {
            "analyst": analyst_filter,
            "review_status": status_filter,
            "false_positive_type": type_filter
        },
        "false_positives": filtered_false_positives
    })

# 误报记录审核API
@app.route('/api/false-positive/<false_positive_id>/review', methods=['POST'])
def review_false_positive(false_positive_id):
    """
    审核误报记录
    """
    try:
        if false_positive_id not in false_positive_store:
            return jsonify({
                "success": False,
                "message": f"误报记录 {false_positive_id} 不存在",
                "error": "False positive record not found"
            }), 404

        data = request.get_json()
        if not data:
            return jsonify({
                "success": False,
                "message": "请求数据不能为空",
                "error": "Invalid request: no JSON data"
            }), 400

        # 必填字段验证
        if 'review_status' not in data or 'reviewed_by' not in data:
            return jsonify({
                "success": False,
                "message": "缺少必填字段: review_status, reviewed_by",
                "error": "Missing required fields"
            }), 400

        # 更新审核信息
        false_positive_store[false_positive_id].update({
            "review_status": data['review_status'],  # approved/rejected
            "reviewed_by": data['reviewed_by'],
            "review_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "review_comments": data.get('review_comments', '')
        })

        print(f"误报记录审核完成: {false_positive_id}")
        print(f"审核状态: {data['review_status']}")
        print(f"审核人: {data['reviewed_by']}")

        return jsonify({
            "success": True,
            "message": "误报记录审核成功",
            "false_positive_id": false_positive_id,
            "review_status": data['review_status'],
            "reviewed_by": data['reviewed_by'],
            "review_time": false_positive_store[false_positive_id]['review_time'],
            "data": false_positive_store[false_positive_id]
        })

    except Exception as e:
        return jsonify({
            "success": False,
            "message": "误报记录审核失败",
            "error": str(e)
        }), 500

@app.route('/api/ai-analysis', methods=['POST'])
def mock_ai_analysis():
    """
    模拟AI分析响应接口
    接收文本内容,从文本中提取UUID,根据UUID返回预设的AI分析结果
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({
                "success": False,
                "error": "No data provided",
                "message": "请提供分析数据"
            }), 400

        # 获取文本内容
        text_content = data.get("text", data.get("content", data.get("uuId", data.get("uuid", ""))))

        if not text_content:
            return jsonify({
                "success": False,
                "error": "Missing text content",
                "message": "缺少文本内容"
            }), 400

        print(f"[AI-ANALYSIS] 收到AI分析请求")
        print(f"[AI-ANALYSIS] 文本内容长度: {len(text_content)} 字符")

        # 从文本中提取UUID
        # 支持多种UUID格式匹配
        import re

        # 定义UUID匹配模式(优先级从高到低)
        uuid_patterns = [
            r'"uuId"\s*:\s*"([^"]+)"',  # JSON中的uuId字段(最高优先级)
            r'"uuid"\s*:\s*"([^"]+)"',  # JSON中的uuid字段
            r'alert-[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}',  # alert-xxx-xxx格式
            r'alert-\d+-[a-f0-9]+',  # alert-数字-十六进制格式
        ]

        uuid = None
        matched_pattern = None

        for i, pattern in enumerate(uuid_patterns):
            matches = re.findall(pattern, text_content, re.IGNORECASE)
            if matches:
                # 如果是分组匹配,取第一个分组
                if isinstance(matches[0], tuple):
                    uuid = matches[0][0] if matches[0][0] else matches[0]
                else:
                    uuid = matches[0]
                matched_pattern = f"模式{i+1}"
                print(f"[AI-ANALYSIS] 使用{matched_pattern}匹配到UUID: {uuid}")
                break

        if not uuid:
            return jsonify({
                "success": False,
                "error": "UUID not found in text",
                "message": "无法从文本中提取UUID",
                "text_preview": text_content[:200] + "..." if len(text_content) > 200 else text_content,
                "supported_patterns": [
                    "alert-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
                    "alert-数字-十六进制",
                    'JSON格式: "uuId": "xxx"'
                ]
            }), 400

        print(f"[AI-ANALYSIS] 提取到的UUID: {uuid}")

        # 加载数据存储以验证UUID
        data_store = load_data_store_data()

        # 预设的两条告警UUID
        alert_1_uuid = "alert-e6332e26-79ab-41dc-801f-567480f98157"
        alert_2_uuid = "alert-1762433472-1eebac4119aa10"

        # 转换为小写进行比较(不区分大小写)
        uuid_lower = uuid.lower()

        # 根据UUID判断返回哪个预设结果
        if uuid_lower == alert_1_uuid:
            # 第一条告警的预设结果
            response_data = {
                "success": True,
                "uuId": "alert-e6332e26-79ab-41dc-801f-567480f98157",
                "conclusion": "攻击告警",
                "chain": "1. **初始行为**:检测到root用户执行命令`bash -c cp /usr/bin/id /usr/bin/fscan && cp /usr/bin/fscan /root`,通过复制系统文件`/usr/bin/id`生成伪装工具`fscan`。\n2. **行为链扩展**:`fscan`被进一步复制到`/root`目录,可能用于持久化或隐蔽攻击。\n3. **关联进程**:sshd进程(`/usr/sbin/sshd`)启动后触发异常命令链,表明攻击可能通过SSH服务入侵。\n4. **规则匹配**:触发3条攻击规则,包括篡改系统应用(TA0003.T1554)、克隆系统应用(TA0005.T1036.003)、网络扫描(TA0007.T1046)。\n5. **高危权限**:所有操作均以`root`权限执行,存在系统提权风险。",
                "response_suggestions": "1. **立即隔离主机**:阻断IP `10.65.196.140`的网络连接,防止进一步渗透。\n2. **进程取证**:检查`/usr/bin/fscan`和`/root`目录文件,验证是否为恶意工具或被篡改。\n3. **日志回溯**:分析sshd日志(`/var/log/secure`),定位攻击者登录路径及凭证泄露风险。\n4. **权限审计**:核查root用户操作记录,检查是否有未授权的sudo权限或密钥配置。\n5. **漏洞加固**:升级EDR系统规则库,禁用不必要的SSH服务功能,限制root远程登录。\n6. **威胁情报关联**:将`fscan`文件哈希(`b5d59dbb24aacc6c4ef153c69cffa337`)提交至威胁情报平台验证。",
                "message": "从文本中成功提取UUID并返回第一条告警的AI分析结果",
                "extracted_uuid": uuid,
                "matched_pattern": matched_pattern,
                "analysis_timestamp": datetime.now().isoformat()
            }

        elif uuid_lower == alert_2_uuid:
            # 第二条告警的预设结果
            response_data = {
                "success": True,
                "uuId": "alert-1762433472-1eebac4119aa10",
                "conclusion": "攻击文件",
                "response_suggestions": [
                    "立即隔离该文件并禁止在生产环境运行",
                    "使用沙箱环境分析其行为模式,确认无实际危害",
                    "检查系统日志和进程列表,确认是否残留异常活动",
                    "对文件进行静态分析,提取特征码用于威胁情报",
                    "向用户明确说明该文件仅用于安全测试,严禁传播或用于非法目的",
                    "建议部署EDR系统实时监控类似脚本行为"
                ],
                "analysis": {
                    "type": "攻击文件",
                    "reasoning": [
                        "文件包含典型的挖矿恶意软件特征:模拟CPU资源占用、挖矿地址配置、隐藏证据功能",
                        "代码结构与真实挖矿病毒高度相似,包含恶意软件常见的模块化设计(初始化/运行/清理流程)",
                        "虽然注释声明为模拟,但代码实现了完整的恶意软件生命周期(感染→执行→清理)",
                        "包含隐蔽性设计(hide_evidence方法模拟日志清理)",
                        "使用暴力哈希计算模拟矿工行为,与真实挖矿软件的特征一致"
                    ]
                },
                "message": "从文本中成功提取UUID并返回第二条告警的AI分析结果",
                "extracted_uuid": uuid,
                "matched_pattern": matched_pattern,
                "analysis_timestamp": datetime.now().isoformat()
            }

        else:
            # UUID不匹配任何预设告警
            # 检查是否在data_store中
            if uuid in data_store:
                return jsonify({
                    "success": False,
                    "error": "No preset AI analysis",
                    "message": f"UUID {uuid} 存在于数据存储中,但没有预设的AI分析结果",
                    "uuId": uuid,
                    "available_uuids": [alert_1_uuid, alert_2_uuid]
                }), 404
            else:
                return jsonify({
                    "success": False,
                    "error": "UUID not found",
                    "message": f"UUID {uuid} 不存在",
                    "available_uuids": [alert_1_uuid, alert_2_uuid]
                }), 404

        print(f"[AI-ANALYSIS] 返回预设AI分析结果: {response_data.get('conclusion')}")
        return jsonify(response_data)

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e),
            "message": "AI分析失败"
        }), 500

@app.route('/api/reload', methods=['POST'])
def reload_data():
    """重新加载所有数据文件（无缓存模式下此操作无意义）"""
    try:
        if NO_CACHE_MODE:
            return jsonify({
                "success": True,
                "message": "无缓存模式下每次请求都会重新加载，无需手动reload",
                "cache_mode": "DISABLED",
                "note": "每次 API 调用都自动从文件加载最新数据"
            })

        # 缓存模式下才需要手动reload
        data_store = load_data_store_data()
        threat_intelligence = load_threat_intelligence_data()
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

if __name__ == '__main__':
    print("启动N8N API模拟服务器...")
    print("服务地址: http://localhost:5000")
    print("API文档: http://localhost:5000")
    print("健康检查: http://localhost:5000/api/health")
    print("示例查询: http://localhost:5000/api/data/550e8400-e29b-41d4-a716-446655440000")
    print("\n按 Ctrl+C 停止服务器")

    app.run(debug=True, host='0.0.0.0', port=5000)