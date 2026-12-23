# -*- coding: utf-8 -*-
"""app.py —— 兼容入口：转发到正式入口 `week15_部署/app.py`。

为什么保留这个文件：
  W14 阶段我先在仓库根写了一个「Capstone 壳」（旧的 5 页签版）。
  W15 收官周按配套附件的要求，正式入口落在 `week15_部署/app.py`
  （基于教师给的 `week15_部署/app.py` 骨架改造，并跑通、录屏、截图）。
  两条入口并存会让人分不清哪个是真的，所以这里改成**纯转发**：
  在仓库根目录执行 `streamlit run app.py` 也能进到 v2.0 的正式界面。

正式用法（README 写的也是这条）：
    cd week15_部署
    python -m streamlit run app.py            # → http://localhost:8501
"""
import os
import runpy

_HERE = os.path.dirname(os.path.abspath(__file__))
runpy.run_path(os.path.join(_HERE, "week15_部署", "app.py"), run_name="__main__")
