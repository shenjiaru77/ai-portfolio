# -*- coding: utf-8 -*-
"""shoot_capstone.py —— 用 CDP 真实点击 Capstone v2.0 的各页签并截图（验收证据）。

不是「拼贴截图」：每张都是真实打开页面、真实点击之后的画面。
用法：python shoot_capstone.py [http://127.0.0.1:8503]
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

import websocket

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "week15_部署", "screenshots")
PORT = 9346


def start_edge(url):
    os.makedirs(OUT, exist_ok=True)
    profile = os.path.join(HERE, "_shot_profile")
    subprocess.Popen([
        EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-first-run", "--no-default-browser-check",
        "--disable-features=msEdgeSync,msEdgeFirstRunExperience",
        "--disable-sync", "--disable-background-networking",
        "--remote-debugging-port=%d" % PORT,
        "--user-data-dir=%s" % profile,
        "--window-size=1400,1000", url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(50):
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT, timeout=2) as r:
                json.loads(r.read().decode())
                return True
        except Exception:
            time.sleep(0.4)
    return False


class CDP:
    def __init__(self, url):
        self.ws = websocket.create_connection(url, timeout=180)
        self.id = 0

    def send(self, method, params=None):
        self.id += 1
        self.ws.send(json.dumps({"id": self.id, "method": method, "params": params or {}}))
        deadline = time.time() + 300
        while time.time() < deadline:
            try:
                msg = json.loads(self.ws.recv())
            except Exception:
                return None
            if msg.get("id") == self.id:
                if "error" in msg:
                    raise RuntimeError("%s: %s" % (method, msg["error"]))
                return msg.get("result", {})
        return None

    def js(self, expr, timeout_ms=90000):
        r = self.send("Runtime.evaluate",
                      {"expression": expr, "awaitPromise": True,
                       "returnByValue": True, "timeout": timeout_ms})
        if r and r.get("exceptionDetails"):
            raise RuntimeError(str(r["exceptionDetails"])[:300])
        return (r or {}).get("result", {}).get("value")

    def shot(self, path):
        r = self.send("Page.captureScreenshot", {"format": "png"})
        if r:
            with open(path, "wb") as f:
                f.write(base64.b64decode(r["data"]))
        return path


def wait_text(c, needle, timeout=90):
    return c.js("""
      new Promise(r => {
        const t0 = Date.now();
        const iv = setInterval(() => {
          const txt = document.body.innerText || '';
          if (txt.includes(%s)) { clearInterval(iv); r(1); }
          else if (Date.now() - t0 > %d) { clearInterval(iv); r(0); }
        }, 400);
      })
    """ % (json.dumps(needle), timeout * 1000))


def click_label(c, text):
    return c.js("""
      (() => {
        const els = Array.from(document.querySelectorAll('label, button, [role=radio], [role=button]'));
        const t = els.find(e => (e.innerText||'').trim().includes(%s));
        if (t) { t.click(); return 'clicked'; }
        return 'not-found';
      })()
    """ % json.dumps(text))


def real_click(c, text):
    """**真实鼠标点击**：Streamlit 的按钮绑的是 React 事件，JS 的 .click() 常常不触发，
    必须用 CDP Input.dispatchMouseEvent 发真实的鼠标按下/抬起。

    按钮查 button 标签；侧栏的 radio 是 label —— 两种都试。"""
    box = c.js("""
      (() => {
        const norm = s => (s||'').replace(/\\s+/g,'');
        const want = norm(%s);
        let el = Array.from(document.querySelectorAll('button'))
          .find(x => norm(x.innerText).includes(want));
        if (!el) el = Array.from(document.querySelectorAll('label'))
          .find(x => norm(x.innerText).includes(want));
        if (!el) return null;
        el.scrollIntoView({block:'center'});
        const r = el.getBoundingClientRect();
        return {x: r.left + r.width/2, y: r.top + r.height/2,
                w: r.width, h: r.height, txt: el.innerText};
      })()
    """ % json.dumps(text))
    if not box:
        print("    [click] 找不到:", text)
        return False
    x, y = box["x"], box["y"]
    for ev in ("mouseMoved", "mousePressed", "mouseReleased"):
        params = {"type": ev, "x": x, "y": y}
        if ev != "mouseMoved":
            params.update({"button": "left", "clickCount": 1})
        c.send("Input.dispatchMouseEvent", params)
        time.sleep(0.08)
    print("    [click] 已点:", text.strip(), "at", int(x), int(y))
    return True


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8503"
    if not start_edge(url):
        print("Edge 启动失败")
        return 1
    time.sleep(2)
    with urllib.request.urlopen("http://127.0.0.1:%d/json" % PORT, timeout=10) as r:
        targets = json.loads(r.read().decode())
    page = [t for t in targets if t.get("type") == "page"][0]
    c = CDP(page["webSocketDebuggerUrl"])
    c.send("Page.enable")
    c.send("Runtime.enable")

    # 关掉 Edge 首启弹窗
    c.js("""(() => {
        const b = Array.from(document.querySelectorAll('button,div[role=button]'))
          .find(x => (x.innerText||'').trim() === '明白');
        if (b) { b.click(); return 1; } return 0; })()""")
    time.sleep(1)

    print("[1] 等首页渲染 ...")
    ok = wait_text(c, "华文小助手 v2.0", 60)
    print("    就绪:", ok)
    time.sleep(1.5)
    p = c.shot(os.path.join(OUT, "capstone_01_主页.png"))
    print("    ", p)

    # ① 口语陪练：真点「开始分析」→ 等结果
    print("[2] ① 口语陪练：真点按钮...")
    wait_text(c, "开始分析", 60)   # 主区域可能比侧栏晚渲染，先等按钮出现
    time.sleep(1)
    real_click(c, "开始分析")
    got = wait_text(c, "转写文本", 240)
    print("    出结果:", got)
    time.sleep(2)
    p = c.shot(os.path.join(OUT, "capstone_02_口语陪练.png"))
    print("    ", p)
    txt = c.js("(document.body.innerText||'').slice(0,1600)")
    print("    页面文本片段:", str(txt)[:600].replace("\n", " | "))

    # ② 看图出题（不点按钮，避免 209 秒等待；只截页面）
    print("[3] 切到 ② 看图出题 ...")
    real_click(c, "看图出题")
    time.sleep(5)
    p = c.shot(os.path.join(OUT, "capstone_03_看图出题.png"))
    print("    ", p)

    # ③ 备课智能体
    print("[4] 切到 ③ 备课智能体 ...")
    real_click(c, "备课智能体")
    time.sleep(5)
    p = c.shot(os.path.join(OUT, "capstone_04_备课智能体.png"))
    print("    ", p)

    # ④ 情绪形象
    print("[5] 切到 ④ 情绪形象 ...")
    real_click(c, "情绪形象")
    time.sleep(5)
    p = c.shot(os.path.join(OUT, "capstone_05_情绪形象.png"))
    print("    ", p)

    # ⑤ 开源改造
    print("[6] 切到 ⑤ 开源改造 ...")
    real_click(c, "开源改造")
    time.sleep(5)
    p = c.shot(os.path.join(OUT, "capstone_06_开源改造.png"))
    print("    ", p)

    try:
        c.ws.close()
    except Exception:
        pass
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
