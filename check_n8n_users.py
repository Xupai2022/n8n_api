#!/usr/bin/env python
# -*- coding: utf-8 -*-
import sqlite3
import sys

db_path = r'C:\Users\User\.n8n\database.sqlite'

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 检查用户数量
    cursor.execute('SELECT COUNT(*) FROM user')
    user_count = cursor.fetchone()[0]
    print(f'用户数量: {user_count}')
    print()

    if user_count > 0:
        # 获取用户列表
        cursor.execute('SELECT id, email, firstName, lastName FROM user')
        print('用户列表:')
        for row in cursor.fetchall():
            print(f'  ID: {row[0]}')
            print(f'  Email: {row[1]}')
            print(f'  Name: {row[2]} {row[3]}')
            print()
    else:
        print('数据库中没有用户数据！')

    conn.close()

except sqlite3.OperationalError as e:
    print(f'数据库错误: {e}')
    print('可能是数据库文件被锁定或损坏')
    sys.exit(1)
except Exception as e:
    print(f'错误: {e}')
    sys.exit(1)
