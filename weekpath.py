"""
weekpath —— 跨周模块导入 + 数据路径 + .env 加载的统一入口。

每个脚本开头固定这三行（照抄即可，第 12 周后可讲解其原理）：

    import os, sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import weekpath; weekpath.load_env()

它解决三个真实问题：
    1. 跨周导入：llm.py 在 week06、rag_qa.py 在 week07，但 W8/W11/W15 都要用它们。
       直接 `from llm import LLM` 会 ModuleNotFoundError。本模块把所有 week*_ 目录
       加入 sys.path，让「一条主线贯穿 16 周」真正跑得通。
    2. 数据路径：不再依赖「当前工作目录」，data_path() 永远指向真实存在的那个文件。
    3. .env 加载：Windows 下 os.getenv() 读不到 .env，需要显式 load_env()。
       未安装 python-dotenv 时安全跳过（此时请用系统环境变量）。

只做路径与环境变量，不做任何业务逻辑，也不上传任何数据。

---------------------------------------------------------------------------
【本文件是「骨架版」与「我的版本」的合并，不是覆盖】

期末配套附件给的 weekpath.py（骨架版）有两处比我的好，我吸收了：
  ① `_register()`：自动扫描所有 `week*` 目录注册进 sys.path。
     我原来手写了一个目录列表，每加一周就要改一次 —— W12/W13/W14 是我踩出来的坑。
  ② `load_env()`：跳过占位值（`your_xxx_here`）不注入。
     这条很关键：占位符被当成真密钥发出去会直接 401，还很难查。

但骨架版有一处不能直接用，我保留了原来的做法：
  ③ `data_path()`：骨架版只找「根目录 /data/」，
     我的 week13/week14 脚本靠「调用者所在目录优先」找各自的素材
     （week14_多模态/data/pic1.jpg），直接换成骨架版会找不到素材、跑不出结果。
     所以我保留了四级回退链：**调用者目录 → 调用者目录/data → 根目录 → 根目录/data**，
     并保持与骨架版兼容的 *parts 调用方式。

三个来源合起来仍然只有一个文件，避免「哪份才是真的」这种维护负担。
"""
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT, "data")

# 根目录下的 data/ 要先进 sys.path（W10 的 生词表.csv 在那儿）
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _register():
    """把代码包根目录和所有 week*_ 目录加入 sys.path（幂等）。

    骨架版的做法：自动扫描，新增一周不用改代码。
    我额外把 prompt-library 也加进去（W2 的提示词模板目录，不以 week 开头）。
    """
    paths = [ROOT]
    for name in sorted(os.listdir(ROOT)):
        p = os.path.join(ROOT, name)
        if os.path.isdir(p) and (name.startswith("week") or name == "prompt-library"):
            paths.append(p)
    for p in paths:
        if p not in sys.path:
            sys.path.insert(0, p)


def root_path(*parts):
    """定位代码包根目录下的文件，例如 root_path("chroma_db")。"""
    if not parts:
        return ROOT
    return os.path.join(ROOT, *parts)


def data_path(filename, base=None, *extra):
    """定位 data/ 下的文件 —— 不依赖「当前工作目录」，脚本从哪跑都找得到。

    查找顺序（我的做法，兼容骨架版）：
      ① base 指定时，相对仓库根目录解析：data_path("a.txt", base="week07_RAG/data")
      ② 调用者所在目录        —— week14_多模态/data/pic1.jpg 这类「就近取材」
      ③ 调用者所在目录/data
      ④ 仓库根目录
      ⑤ 仓库根目录/data      —— 骨架版唯一认的地方，作为兜底
    都��存在时返回第一个候选路径（便于报错时看清意图）。
    """
    if base:
        return os.path.join(ROOT, base, filename, *extra)
    here = ROOT
    try:
        # sys._getframe(1) = 调用 data_path 的那一帧；它的 f_globals 属于调用方模块
        caller_file = sys._getframe(1).f_globals.get("__file__")
        if caller_file:
            here = os.path.dirname(os.path.abspath(caller_file))
    except Exception:
        pass
    candidates = [
        os.path.join(here, filename, *extra),
        os.path.join(here, "data", filename, *extra),
        os.path.join(ROOT, filename, *extra),
        os.path.join(ROOT, "data", filename, *extra),
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return candidates[0]


def _read_qwen_key_from_registry():
    """Windows 用户环境变量兜底：QWEN_API_KEY 常配置在用户变量里，
    终端/IDE 启动早于变量设置时 os.environ 读不到，这里直读注册表。"""
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_READ)
        v, _ = winreg.QueryValueEx(k, "QWEN_API_KEY")
        winreg.CloseKey(k)
        if v and str(v).startswith("sk-"):
            return str(v).strip()
    except Exception:
        pass
    return None


def load_env():
    """读取根目录 .env 到环境变量；未安装 python-dotenv 时仅跳过 .env。

    注意（骨架版的改进，我保留了）：
        .env 里未填写的占位值（如 your_deepseek_key_here）一律不注入，
        避免占位符被当成真密钥发出去导致 401。
    最后补 QWEN_API_KEY 注册表兜底（Windows 用户环境变量）。
    """
    try:
        from dotenv import dotenv_values
        env_file = os.path.join(ROOT, ".env")
        if os.path.exists(env_file):
            for k, v in (dotenv_values(env_file) or {}).items():
                if not v or "your_" in v or v.endswith("_here"):
                    continue  # 占位值不注入
                os.environ.setdefault(k, v)
    except ImportError:
        pass
    if not os.environ.get("QWEN_API_KEY"):
        v = _read_qwen_key_from_registry()
        if v:
            os.environ["QWEN_API_KEY"] = v
    return True


_register()

if __name__ == "__main__":
    print("代码包根目录：", ROOT)
    print("数据目录：", DATA_DIR)
    print("已加入 sys.path 的周目录：")
    for p in sorted(sys.path):
        b = os.path.basename(p)
        if os.path.isdir(p) and (b.startswith("week") or b == "prompt-library"):
            print("   ", b)
    print(".env 加载：", "成功" if load_env() else "跳过（未安装 python-dotenv 或无 .env）")
