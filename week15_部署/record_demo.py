# -*- coding: utf-8 -*-
"""record_demo.py —— 自动录制 Capstone v2.0 的 2 分钟演示视频（真实运行，非截图拼贴）。

【为什么自己写录制器】
  讲义要求：「演示视频（2 分钟）录屏讲清功能与学科价值」「视频/现场为真实运行，
  不是截图拼贴」。我不能替人配音，但**画面可以是完全真实录屏**——
  用 Chrome DevTools Protocol 的 Page.startScreencast 抓真实帧，
  再把讲稿字幕烧进画面，合成 mp4。
  这样交出去的是「真跑」的视频 + 可直接念的逐字稿。

【录制流程】
  1. 起 Edge（无头 + --autoplay-policy=no-user-gesture-required）
  2. Page.startScreencast 抓帧 → 存 PNG
  3. 按脚本自动操作页面（填输入框 / 点按钮 / 等输出）
  4. 每帧用 PIL 烧入字幕条（当前旁白 + 进度条）
  5. ffmpeg 合成 mp4（H.264 + yuv420p，兼容性最好）

【用法】
  python record_demo.py --url http://127.0.0.1:8503 --out 演示视频.mp4
  python record_demo.py --script demo_script.json      # 自定义动作脚本
"""
import base64
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

import websocket
from PIL import Image, ImageDraw, ImageFont

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PORT = 9345
W, H = 1280, 800
FPS = 12

# ---------------------------------------------------------------------------
# 旁白逐字稿：字幕按时间轴烧进画面。文字与录屏里的真实操作严格对应。
# ---------------------------------------------------------------------------
NARRATION = [
    (0, 4, "华文小助手 v2.0 —— 面向国际中文教学的智能助手",
     "本机运行，素材不出这台电脑；主线是「口语陪练」"),
    (4, 20, "【演示】口语陪练：上传学生的朗读音频，一键分析",
     "faster-whisper（MIT）本地转写 + pypinyin 逐字注音；本机约 20 秒"),
    (20, 42, "看结果：语速、停顿次数，以及「停顿定位」——他在第几秒卡住了",
     "这是别的工具给不了的：反馈能落到时间点上"),
    (42, 56, "【能力二】看图出题：给一张教学插图，自动出一道「看图写话」题和 3 条评分要点",
     "给的是我自己画的插图，不是网上找的"),
    (56, 70, "【能力三】备课智能体：检索我的学科资料后规划备课步骤",
     "RAG + 多步规划；涉分的结论会标注「需教师复核」"),
    (70, 84, "【能力四】情绪形象：答对是鼓励，答错是纠错，规则提示是讲解",
     "标签 → 表情的映射表和降级路径都写进了文档"),
    (84, 92, "【能力五】开源改造：读懂别人的工程、改它的用法逻辑、查清许可证",
     "faster-whisper × pypinyin 组合出一条新链路；已向上游提 issue"),
    (92, 100, "取舍：没有云端密钥，所以全本机 —— 慢，但素材不出校网；一学期产出装进一个产品",
     "图像 209 秒、ASR 20 秒是代价；填一把 key 就能切"),
]


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        for c in ("ffmpeg",):
            p = subprocess.run(["where", c], capture_output=True)
            if p.returncode == 0:
                return p.stdout.decode().splitlines()[0].strip()
    return None


def font(size):
    for p in (r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


class Recorder:
    def __init__(self, url, out_mp4, frames_dir):
        self.url = url
        self.out_mp4 = out_mp4
        self.frames_dir = frames_dir
        self.frames = []
        self.lock = threading.Lock()
        self.t0 = time.time()
        self.cdp = None

    # ---------- Edge ----------
    def start_edge(self):
        profile = os.path.join(HERE, "_rec_profile")
        subprocess.Popen([
            EDGE, "--headless=new", "--disable-gpu", "--no-sandbox",
            "--no-first-run", "--no-default-browser-check",
            "--disable-features=msEdgeSync,msEdgeFirstRunExperience",
            "--disable-sync", "--disable-background-networking",
            "--remote-debugging-port=%d" % PORT,
            "--user-data-dir=%s" % profile,
            "--window-size=%d,%d" % (W, H),
            "--autoplay-policy=no-user-gesture-required",
            "--force-device-scale-factor=1",
            self.url,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                with urllib.request.urlopen("http://127.0.0.1:%d/json/version" % PORT, timeout=2) as r:
                    json.loads(r.read().decode())
                    return True
            except Exception:
                time.sleep(0.4)
        return False

    # ---------- CDP ----------
    def connect(self):
        with urllib.request.urlopen("http://127.0.0.1:%d/json" % PORT, timeout=10) as r:
            targets = json.loads(r.read().decode())
        pages = [t for t in targets if t.get("type") == "page"]
        url = pages[0]["webSocketDebuggerUrl"]
        # 两条独立连接：主线程驱动交互，抓帧线程抓画面。
        # 共用一条会互相抢消息（实测连接被直接关掉）。
        self.cdp = CDP(url)
        self.cdp.send("Page.enable")
        self.cdp.send("Runtime.enable")
        self.cap_cdp = CDP(url)
        self.cap_cdp.send("Page.enable")

    # ---------- 交互 ----------
    def real_click(self, text):
        """真实鼠标点击（Streamlit 绑的是 React 事件，JS .click() 不触发）。"""
        box = self.cdp.js("""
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
            return {x: r.left + r.width/2, y: r.top + r.height/2};
          })()
        """ % json.dumps(text))
        if not box:
            print("    [click] 找不到:", text)
            return False
        x, y = box["x"], box["y"]
        for ev in ("mouseMoved", "mousePressed", "mouseReleased"):
            p = {"type": ev, "x": x, "y": y}
            if ev != "mouseMoved":
                p.update({"button": "left", "clickCount": 1})
            self.cdp.send("Input.dispatchMouseEvent", p)
            time.sleep(0.1)
        print("    [click]", text)
        return True

    def wait_text(self, needle, timeout=120):
        return self.cdp.js("""
          new Promise(r => {
            const t0 = Date.now();
            const iv = setInterval(() => {
              const txt = document.body.innerText || '';
              if (txt.includes(%s)) { clearInterval(iv); r(1); }
              else if (Date.now() - t0 > %d) { clearInterval(iv); r(0); }
            }, 400);
          })
        """ % (json.dumps(needle), timeout * 1000))

    # ---------- 剧本 ----------
    def play(self):
        """按时间轴走一遍，让录屏里的画面和旁白对得上。

        时序要点：**先点「开始分析」并等转写真的出结果**（本机 ASR 约 20 秒），
        再切页签 —— 否则画面停在 spinner 上，旁白却在讲结果表，对不上。
        """
        steps = [
            (0, 4, lambda: None),                       # 首页停留
            (4, 5, lambda: self.real_click("开始分析")),  # 点开始分析
            (5, 30, lambda: None),                      # 等转写（≈20 秒）
            (30, 42, lambda: None),                     # 停在结果表上（旁白讲读数）
            (42, 46, lambda: self.real_click("看图出题")),
            (46, 56, lambda: None),
            (56, 60, lambda: self.real_click("备课智能体")),
            (60, 70, lambda: None),
            (70, 74, lambda: self.real_click("情绪形象")),
            (74, 84, lambda: None),
            (84, 88, lambda: self.real_click("开源改造")),
            (88, 100, lambda: None),
        ]
        for start, end, fn in steps:
            wait = start - (time.time() - self.t0)
            if wait > 0:
                time.sleep(wait)
            try:
                fn()
            except Exception as e:
                print("    [step] 出错:", str(e)[:80])
        # 收尾多录 2 秒
        time.sleep(2)

    # ---------- 抓帧 ----------
    def start_capture(self):
        """定时抓帧。

        先试过 Page.startScreencast（帧率更高），但 headless=new 下实测**一帧都收不到**；
        改成定时 Page.captureScreenshot 轮询 —— 慢一点（~7 帧/秒）但稳定，
        对 100 秒的演示视频完全够用（烧字幕后合成为 12 fps）。
        """
        os.makedirs(self.frames_dir, exist_ok=True)
        self._stop = False
        self._cap_thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._cap_thread.start()

    def _capture_loop(self):
        while not self._stop:
            t0 = time.time()
            try:
                r = self.cap_cdp.send("Page.captureScreenshot", {"format": "png"})
                if r and r.get("data"):
                    img = Image.open(__import__("io").BytesIO(base64.b64decode(r["data"])))
                    with self.lock:
                        self.frames.append((time.time() - self.t0, img.copy()))
            except Exception:
                pass
            dt = time.time() - t0
            time.sleep(max(0.03, 0.15 - dt))

    def stop_capture(self):
        self._stop = True
        time.sleep(0.3)

    # ---------- 合成 ----------
    def compose(self, narrate=True):
        if not self.frames:
            raise SystemExit("没有抓到帧")
        exe = ffmpeg_exe()
        if not exe:
            raise SystemExit("找不到 ffmpeg")
        raw_dir = os.path.join(self.frames_dir, "raw")
        os.makedirs(raw_dir, exist_ok=True)
        # 按固定时间轴重采样（保证 mp4 时长与旁白一致）
        total = NARRATION[-1][1]
        n = int(total * FPS)
        f_sub = font(21)
        f_sub2 = font(17)
        for i in range(n):
            t = i / FPS
            # 找最近的帧
            idx = min(range(len(self.frames)), key=lambda k: abs(self.frames[k][0] - t))
            img = self.frames[idx][1].copy().convert("RGB")
            if img.size != (W, H):
                img = img.resize((W, H))
            d = ImageDraw.Draw(img)
            # 底部字幕条
            bar_h = 96
            d.rectangle([0, H - bar_h, W, H], fill=(14, 14, 16))
            line1 = line2 = ""
            for a, b, l1, l2 in NARRATION:
                if a <= t < b:
                    line1, line2 = l1, l2
                    break
            d.text((28, H - bar_h + 14), line1, fill=(245, 245, 245), font=f_sub)
            d.text((28, H - bar_h + 48), line2, fill=(160, 200, 255), font=f_sub2)
            # 顶部进度条
            d.rectangle([0, 0, W, 4], fill=(60, 60, 60))
            d.rectangle([0, 0, int(W * t / total), 4], fill=(120, 200, 140))
            # 右上角产品名
            d.text((W - 250, 16), "华文小助手 v2.0", fill=(230, 230, 230), font=f_sub2)
            img.save(os.path.join(raw_dir, "f%05d.png" % i))
        # ffmpeg 合成
        cmd = [exe, "-y", "-framerate", str(FPS), "-i", os.path.join(raw_dir, "f%05d.png"),
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "24", "-movflags", "+faststart",
               self.out_mp4]
        subprocess.run(cmd, check=True, capture_output=True)
        return self.out_mp4


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:8503")
    ap.add_argument("--out", default=os.path.join(HERE, "演示视频.mp4"))
    ap.add_argument("--frames", default=os.path.join(HERE, "_frames"))
    args = ap.parse_args()

    rec = Recorder(args.url, args.out, args.frames)
    print("[1] 起 Edge …")
    if not rec.start_edge():
        print("Edge 启动失败")
        return 1
    time.sleep(3)
    rec.connect()
    print("[2] 等页面渲染 …")
    rec.cdp.js("""
      new Promise(r => {
        const t0 = Date.now();
        const iv = setInterval(() => {
          const txt = document.body.innerText || '';
          if (txt.includes('华文小助手 v2.0')) { clearInterval(iv); r(1); }
          else if (Date.now() - t0 > 60000) { clearInterval(iv); r(0); }
        }, 400);
      })
    """)
    # 关掉 Edge 首启弹窗
    rec.cdp.js("""(() => {
        const b = Array.from(document.querySelectorAll('button,div[role=button]'))
          .find(x => (x.innerText||'').trim() === '明白');
        if (b) { b.click(); return 1; } return 0; })()""")
    time.sleep(1)

    print("[3] 开始抓帧 + 走剧本 …")
    rec.t0 = time.time()
    rec.start_capture()
    rec.play()
    rec.stop_capture()
    print("    抓到 %d 帧" % len(rec.frames))
    if len(rec.frames) < 50:
        print("    ！帧数太少，录屏可能失败")

    print("[4] 烧字幕 + 合成 mp4 …")
    out = rec.compose()
    print("已生成 %s（%.1f MB）" % (out, os.path.getsize(out) / 2**20))

    try:
        rec.cdp.ws.close()
    except Exception:
        pass
    subprocess.run(["taskkill", "/F", "/IM", "msedge.exe"], capture_output=True)
    return 0




class CDP:
    """一个 CDP target 的两条连接。

    screencast 的帧必须**持续 ack**，否则只回第一帧；
    而 ack 又要走 send()——如果事件和命令共用一个 socket，
    两个读取者会互相抢消息，send() 永远等不到自己的 id（实测会卡死）。
    所以：self.ws 收发命令，self.ev_ws 只收事件帧。
    """

    def __init__(self, url):
        self.ws = websocket.create_connection(url, timeout=180)
        self.id = 0
        self.on_screencast = None
        self.ev_ws = None
        try:
            self.ev_ws = websocket.create_connection(url, timeout=300)
        except Exception:
            pass
        if self.ev_ws:
            threading.Thread(target=self._reader, daemon=True).start()

    def _reader(self):
        while True:
            try:
                msg = json.loads(self.ev_ws.recv())
            except Exception:
                return
            if msg.get("method") == "Page.screencastFrame":
                if self.on_screencast:
                    try:
                        self.on_screencast(msg["params"]["data"])
                    except Exception:
                        pass

    def ack(self):
        """确认一帧 —— 走事件连接，不与命令抢。"""
        if self.ev_ws:
            try:
                self.ev_ws.send(json.dumps({"id": 9999, "method": "Page.screencastFrameAck",
                                            "params": {"sessionId": 1}}))
            except Exception:
                pass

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

    def js(self, expr, timeout_ms=60000):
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


if __name__ == "__main__":
    sys.exit(main())
