# -*- coding: utf-8 -*-
"""capstone_shot.py —— 截 Capstone v2.0（Streamlit）的真实界面。

为什么用 CDP 而不是「注入脚本 + virtual-time-budget」：
    Streamlit 是前端渲染的，HTML 里没有页面内容；
    注入脚本要等 React 挂载，时机很难卡准。CDP 可以等页面真正就绪再截图。

用法：python capstone_shot.py [http://127.0.0.1:8501]
"""
import base64
import json
import os
import subprocess
import sys
import time
import urllib.request

import websocket

EDGE = r"C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe"
if not os.path.exists(EDGE):
    EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "week14_多模态", "screenshots")
PORT = 9334


def start_edge(url):
    os.makedirs(OUT, exist_ok=True)
    profile = os.path.join(HERE, "_cdp_profile2")
    subprocess.Popen([
        EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--no-first-run", "--no-default-browser-check",
        "--disable-features=msEdgeSync,msEdgeFirstRunExperience",
        "--disable-sync", "--disable-background-networking",
        "--remote-debugging-port=%d" % PORT,
        "--user-data-dir=%s" % profile,
        "--window-size=1400,1000", url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        try:
            with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT, timeout=2) as r:
                json.loads(r.read().decode())
                return True
        except Exception:
            time.sleep(0.5)
    return False


class CDP:
    def __init__(self, url):
        # Streamlit 首次渲染慢，socket 超时必须大于页面等待上限
        self.ws = websocket.create_connection(url, timeout=180)
        self.id = 0

    def send(self, method, params=None):
        self.id += 1
        self.ws.send(json.dumps({"id": self.id, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.id:
                if "error" in msg:
                    raise RuntimeError("%s: %s" % (method, msg["error"]))
                return msg.get("result", {})

    def js(self, expr, timeout_ms=30000):
        r = self.send("Runtime.evaluate",
                      {"expression": expr, "awaitPromise": True,
                       "returnByValue": True, "timeout": timeout_ms})
        if r.get("exceptionDetails"):
            raise RuntimeError(str(r["exceptionDetails"])[:300])
        return r.get("result", {}).get("value")

    def shot(self, path):
        r = self.send("Page.captureScreenshot", {"format": "png"})
        with open(path, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        return path


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8501"
    if not start_edge(url):
        print("Edge 启动失败")
        return 1
    time.sleep(2)
    with urllib.request.urlopen("http://127.0.0.1:%d/json" % PORT, timeout=10) as r:
        targets = json.loads(r.read().decode())
    pages = [t for t in targets if t.get("type") == "page"]
    c = CDP(pages[0]["webSocketDebuggerUrl"])
    c.send("Page.enable")
    c.send("Runtime.enable")

    print("[1] 关掉首启弹窗 + 等 Streamlit 渲染完 ...")
    # Edge 首次运行会弹「同步浏览数据」，先把它点掉
    c.js("""
      (() => {
        const btn = Array.from(document.querySelectorAll('button,div[role=button]'))
          .find(b => (b.innerText||'').trim() === '明白');
        if (btn) { btn.click(); return 'closed'; }
        return 'no-dialog';
      })()
    """)
    time.sleep(1)
    ok = c.js("""
      new Promise(r => {
        const t0 = Date.now();
        const iv = setInterval(() => {
          const txt = document.body.innerText || '';
          if (txt.includes('华文小助手')) { clearInterval(iv); r(txt.slice(0,300)); }
          else if (Date.now() - t0 > 45000) { clearInterval(iv); r('TIMEOUT:' + txt.slice(0,200)); }
        }, 500);
      })
    """, timeout_ms=60000)
    print("    页面文本:", str(ok)[:200].replace("\n", " | "))
    time.sleep(2)
    p = c.shot(os.path.join(OUT, "capstone_v2.png"))
    print("    截图:", p)

    # 切到「⑤ 开源改造」页签再截一张
    c.js("""
      (() => {
        const labels = Array.from(document.querySelectorAll('label'));
        const t = labels.find(l => l.innerText && l.innerText.includes('开源改造'));
        if (t) { t.click(); return true; }
        return false;
      })()
    """)
    time.sleep(4)
    p2 = c.shot(os.path.join(OUT, "capstone_oss.png"))
    print("    截图:", p2)

    try:
        c.ws.close()
    except Exception:
        pass
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
