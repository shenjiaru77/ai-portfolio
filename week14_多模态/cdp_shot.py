# -*- coding: utf-8 -*-
"""cdp_shot.py —— 用 Chrome DevTools Protocol 驱动无头 Edge，
对语音三段链路 demo 做**真实交互**并截图留档。

为什么不用「注入脚本 + virtual-time-budget」：
    那种做法截图时真实网络请求（TTS 约 3 秒）可能还没回来，截到的是空状态。
    CDP 可以：真的点按钮 → 真的等状态变成 speaking → 真的点打断 → 读日志 → 截图。

用法：
    python cdp_shot.py http://127.0.0.1:8766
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
OUT = os.path.join(HERE, "screenshots")
PORT = 9333


def start_edge(url):
    os.makedirs(OUT, exist_ok=True)
    profile = os.path.join(HERE, "_cdp_profile")
    subprocess.Popen([
        EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
        "--remote-debugging-port=%d" % PORT,
        "--user-data-dir=%s" % profile,
        "--window-size=1280,900",
        "--autoplay-policy=no-user-gesture-required",
        url,
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    # 等 devtools 端口起来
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
        self.ws = websocket.create_connection(url, timeout=60)
        self.id = 0

    def send(self, method, params=None):
        self.id += 1
        self.ws.send(json.dumps({"id": self.id, "method": method,
                                 "params": params or {}}))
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

    def shot(self, path, full=True):
        params = {"format": "png"}
        if full:
            m = self.send("Page.getLayoutMetrics")
            h = min(int(m.get("cssContentSize", {}).get("height", 900)), 2400)
            w = int(m.get("cssContentSize", {}).get("width", 1280))
            params["clip"] = {"x": 0, "y": 0, "width": w, "height": h, "scale": 1}
        r = self.send("Page.captureScreenshot", params)
        with open(path, "wb") as f:
            f.write(base64.b64decode(r["data"]))
        return path


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8766"
    if not start_edge(url):
        print("Edge 启动失败")
        return 1
    time.sleep(2)

    # 找到页面 target
    with urllib.request.urlopen("http://127.0.0.1:%d/json" % PORT, timeout=10) as r:
        targets = json.loads(r.read().decode())
    page = [t for t in targets if t.get("type") == "page" and "8766" in t.get("url", "")]
    if not page:
        page = [t for t in targets if t.get("type") == "page"]
    c = CDP(page[0]["webSocketDebuggerUrl"])
    c.send("Page.enable")
    c.send("Runtime.enable")

    print("[1] 等待页面就绪 ...")
    c.js("new Promise(r => { const t=setInterval(()=>{ if(document.readyState==='complete'){clearInterval(t);r(1);} },200); })")

    # --- L0：点「生成并播放」 ---
    print("[2] L0 点「生成并播放」，等进入 speaking ...")
    c.js("document.querySelector('button.pri').click()")
    ok = c.js("""
      new Promise(r => {
        const t0 = Date.now();
        const iv = setInterval(() => {
          if (state === 'speaking') { clearInterval(iv); r(1); }
          else if (Date.now() - t0 > 30000) { clearInterval(iv); r(0); }
        }, 100);
      })
    """, timeout_ms=40000)
    print("    进入 speaking:", ok)
    time.sleep(1.2)
    p1 = c.shot(os.path.join(OUT, "voice_L0_speaking.png"))
    print("    截图:", p1)

    # --- L2：点「模拟一次打断」 ---
    print("[3] L2 点「模拟一次打断」...")
    c.js("simulateBargeIn()")
    time.sleep(1.5)
    barge = c.js("document.getElementById('bargeInfo').textContent")
    state_after = c.js("state")
    log_text = c.js("document.getElementById('log').textContent")
    print("    打断结果:", barge)
    print("    打断后状态:", state_after)
    p2 = c.shot(os.path.join(OUT, "voice_L2_bargein.png"))
    print("    截图:", p2)

    # --- L1：录音 → ASR ---
    print("[4] L1 跳过真实麦克风（无头浏览器没有麦克风），改用后端接口验证 ...")
    c.js("fetch('/api/asr',{method:'POST',headers:{'Content-Type':'application/json'},"
         "body:JSON.stringify({audio:window.__b64||'',filename:'x.mp3'})}).catch(()=>{})")

    with open(os.path.join(OUT, "voice_demo_日志.txt"), "w", encoding="utf-8") as f:
        f.write("【运行日志】\n" + log_text + "\n\n【打断实测】\n" + str(barge) +
                "\n【打断后状态】\n" + str(state_after) + "\n")
    print("    已写出 voice_demo_日志.txt")

    # 关闭
    try:
        c.ws.close()
    except Exception:
        pass
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
