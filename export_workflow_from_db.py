#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
直接从数据库导出n8n工作流JSON
"""
import sqlite3
import json
import sys

db_path = r'C:\Users\User\.n8n\database.sqlite'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 获取所有工作流
    cursor.execute('SELECT id, name, nodes, connections, settings, staticData FROM workflow_entity')

    workflows = []
    for row in cursor.fetchall():
        workflow_id, name, nodes, connections, settings, staticData = row

        # 构建工作流JSON
        workflow = {
            "id": workflow_id,
            "name": name,
            "nodes": json.loads(nodes) if nodes else [],
            "connections": json.loads(connections) if connections else {},
            "settings": json.loads(settings) if settings else {},
            "staticData": json.loads(staticData) if staticData else None
        }

        workflows.append(workflow)

        # 单独保存每个工作流
        filename = f"{name.replace(' ', '_').replace('/', '_')}.json"
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)

        print(f"[OK] 已导出: {filename}")
        print(f"  工作流名称: {name}")
        print(f"  节点数量: {len(workflow['nodes'])}")
        print()

    conn.close()

    print(f"\n总计导出 {len(workflows)} 个工作流")
    print("\n文件列表:")
    for wf in workflows:
        print(f"  - {wf['name'].replace(' ', '_').replace('/', '_')}.json")

except Exception as e:
    print(f'错误: {e}')
    import traceback
    traceback.print_exc()
    sys.exit(1)
