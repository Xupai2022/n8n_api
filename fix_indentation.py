#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
修复mock_api_server.py的缩进问题
"""

def fix_indentation():
    with open('mock_api_server.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()

    fixed_lines = []
    i = 0
    while i < len(lines):
        line = lines[i]

        # 如果是函数定义行
        if line.strip().startswith('def ') or line.strip().startswith('class '):
            fixed_lines.append(line)
            i += 1

            # 找到函数体并修复缩进
            while i < len(lines):
                current_line = lines[i]
                stripped = current_line.strip()

                # 空行直接添加
                if not stripped:
                    fixed_lines.append(current_line)
                    i += 1
                    continue

                # 如果遇到新的函数或类定义，退出当前函数处理
                if (stripped.startswith('def ') or stripped.startswith('class ') or
                    stripped.startswith('@app.route')):
                    break

                # 计算正确的缩进
                if stripped.startswith(('try:', 'except', 'if ', 'else:', 'elif ',
                                      'for ', 'while ', 'with ')):
                    # 控制语句需要4个空格缩进
                    fixed_line = '    ' + stripped + '\n'
                elif stripped.startswith(('return ', 'print(', 'global ', 'import ',
                                           'pass', 'break', 'continue')):
                    # 语句体需要4个空格缩进
                    fixed_line = '    ' + stripped + '\n'
                elif stripped.startswith(('#',)):
                    # 注释也需要4个空格缩进
                    fixed_line = '    ' + stripped + '\n'
                elif stripped.endswith(':'):
                    # 以冒号结尾的语句（如if, for, try等）
                    fixed_line = '    ' + stripped + '\n'
                else:
                    # 其他语句，如果是代码块内部，需要8个空格缩进
                    # 但我们这里简化处理，先统一4个空格
                    fixed_line = '    ' + stripped + '\n'

                fixed_lines.append(fixed_line)
                i += 1

        else:
            # 非函数定义的行直接添加（如import、全局变量等）
            fixed_lines.append(line)
            i += 1

    return fixed_lines

def main():
    print("开始修复缩进问题...")

    try:
        fixed_lines = fix_indentation()

        # 写入修复后的文件
        with open('mock_api_server.py', 'w', encoding='utf-8') as f:
            f.writelines(fixed_lines)

        print("缩进修复完成")

        # 验证语法
        import ast
        with open('mock_api_server.py', 'r', encoding='utf-8') as f:
            content = f.read()

        try:
            ast.parse(content)
            print("语法检查通过")
        except SyntaxError as e:
            print(f"仍有语法错误: 第{e.lineno}行 - {e.msg}")

    except Exception as e:
        print(f"修复过程出错: {e}")

if __name__ == '__main__':
    main()