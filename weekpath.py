"""
weekpath.py（仓库根目录）— 统一注册各周目录 + 加载 .env

用途：
  1. 集中加载根目录 .env（Windows 下 os.getenv() 读不到 .env，必须显式加载）
  2. 把各周目录注册进 sys.path，供跨周 import：W7/W8 里 `from llm import LLM` 找不到时，
     先 `import weekpath`（或 `from weekpath import *`）再 import llm。
  3. 提供不依赖「当前工作目录」的数据路径解析（data_path），W7 的知识库文件靠它定位。

与 week04_API/weekpath.py 的接口保持一致（load_dotenv + root_path），
所以 W4 的脚本从根目录 import 也不会坏。
"""
import os
import sys

from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.abspath(__file__))

# 加载仓库根目录的 .env
load_dotenv(os.path.join(ROOT, ".env"))


def load_env():
    """加载仓库根目录 .env（可重复调用；不覆盖已经存在的环境变量）。"""
    load_dotenv(os.path.join(ROOT, ".env"), override=False)


def root_path(filename):
    """返回仓库根目录下指定文件的绝对路径。"""
    return os.path.join(ROOT, filename)


def data_path(filename, base=None):
    """返回数据文件的绝对路径 —— 不依赖「当前工作目录」，脚本从哪跑都找得到。

    base 指定时，相对仓库根目录解析：data_path("a.txt", base="week07_RAG/data")
    base 不指定时，按「调用者所在目录 → 调用者目录/data → 仓库根 → 仓库根/data」
    的顺序找第一个真实存在的文件；都不存在时返回第一个候选路径（便于报错时看清意图）。
    """
    if base:
        return os.path.join(ROOT, base, filename)
    here = ROOT
    try:
        # sys._getframe(1) = 调用 data_path 的那一帧；它的 f_globals 属于调用方模块
        caller_file = sys._getframe(1).f_globals.get("__file__")
        if caller_file:
            here = os.path.dirname(os.path.abspath(caller_file))
    except Exception:
        pass
    candidates = [
        os.path.join(here, filename),
        os.path.join(here, "data", filename),
        os.path.join(ROOT, filename),
        os.path.join(ROOT, "data", filename),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return candidates[0]


# 固定三行：注册各周目录进 sys.path，跨周 import 才找得到
for _week in ("week01_仓库初始化", "prompt-library", "week03_AI结对编程",
              "week04_API", "week05_LocalDeploy", "week06_双引擎", "week07_RAG",
              "week08", "week09", "week10_MCP", "week11_智能体"):
    _p = os.path.join(ROOT, _week)
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)
