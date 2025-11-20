#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sqlite3
import sys

db_path = r'C:\Users\User\.n8n\database.sqlite'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 检查工作流数量
    cursor.execute('SELECT COUNT(*) FROM workflow_entity')
    workflow_count = cursor.fetchone()[0]
    print(f'工作流数量: {workflow_count}')
    print()

    if workflow_count > 0:
        # 获取工作流列表
        cursor.execute('SELECT id, name, active, createdAt, updatedAt FROM workflow_entity ORDER BY updatedAt DESC LIMIT 10')
        print('最近的工作流:')
        print('-' * 80)
        for row in cursor.fetchall():
            print(f'名称: {row[1]}')
            print(f'  ID: {row[0]}')
            print(f'  激活状态: {"是" if row[2] else "否"}')
            print(f'  创建时间: {row[3]}')
            print(f'  更新时间: {row[4]}')
            print()
    else:
        print('数据库中没有工作流！')

    # 检查凭证
    cursor.execute('SELECT COUNT(*) FROM credentials_entity')
    cred_count = cursor.fetchone()[0]
    print(f'\n凭证数量: {cred_count}')

    conn.close()

except Exception as e:
    print(f'错误: {e}')
    sys.exit(1)
