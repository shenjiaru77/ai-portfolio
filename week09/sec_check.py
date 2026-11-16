# -*- coding: utf-8 -*-
"""安全边界自检：把几条越权表达式丢给计算器，看它是不是都拒绝。

运行：python sec_check.py
（讲义第五节：计算器绝不能用裸 eval；拒绝不是失败演示，拒绝记录就是安全边界生效的证据。）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tool_agent as t

CASES = [
    "35*24",                                  # 正常算式
    "__import__('os').system('echo hacked')", # 导入模块执行命令
    "open('.env').read()",                    # 读密钥文件
    "().__class__.__base__.__subclasses__()",  # 绕过 __builtins__
    "1/0",                                    # 除零
]

if __name__ == "__main__":
    for c in CASES:
        print("calc(%r) -> %s" % (c, t.calc(c)))
