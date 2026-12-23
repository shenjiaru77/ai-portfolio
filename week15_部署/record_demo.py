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
    (0, 6, "华文小助手 v2.0 —— 面向国际中文教学的智能助手",
     "本机运行，素材不出这台电脑"),
    (6, 16, "【能力一】看图出题：给一张教学插图，自动出一道「看图写话」练习题和 3 条评分要点",
     "给的是我自己画的插图，不是网上找的"),
    (16, 30, "【能力二】口语练习三件套：录音 → 转写 → 语速与停顿报告 + 逐字注音",
     "faster-whisper（MIT）本地转写，pypinyin 逐字注音"),
    (30, 44, "【能力三】情绪驱动的形象：答对是鼓励，答错是纠错，规则提示是讲解",
     "标签 → 表情的映射表和降级路径都写进了文档"),
    (44, 58, "【能力四】语音三段链路：朗读 → 转写上屏 → 说话即停（barge-in）",
     "打断实测响应 1 毫秒"),
    (58, 72, "【能力五】备课智能体：检索我的学科资料后规划备课步骤，涉分结论标注「需教师复核」",
     "W11 的提示注入实验也留了记录"),
    (72, 86, "取舍：没有云端密钥，所以全部走本机 —— 慢，但素材不出校网；"
             "图像 209 秒、ASR 20 秒是代价",
     "云端填一把 key 就能切，调用形态完全一样"),
    (86, 100, "这就是一学期的产出装进一个产品：RAG + 工具调用 + MCP + 多步规划 + 低代码 + "
              "形象 + 多模态",
     "全部本机可跑，README 可复现"),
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
        self.cdp = CDP(pages[0]["webSocketDebuggerUrl"])
        self.cdp.send("Page.enable")
        self.cdp.send("Runtime.enable")

    # ---------- 抓帧 ----------
    def start_capture(self):
        os.makedirs(self.frames_dir, exist_ok=True)
        self.cdp.send("Page.startScreencast",
                      {"format": "png", "everyNthFrame": 1, "maxWidth": W, "maxHeight": H})
        self.cdp.on_screencast = self._on_frame
        threading.Thread(target=self._capture_loop, daemon=True).start()

    def _capture_loop(self):
        # startScreencast 需要持续 ack，否则只回第一帧
        while not self.stop_flag:
            time.sleep(0.08)

    def _on_frame(self, data):
        try:
            img = Image.open(__import__("io").BytesIO(base64.b64decode(data)))
            with self.lock:
                self.frames.append((time.time() - self.t0, img.copy()))
            self.cdp.send("Page.screencastFrameAck", {"sessionId": 1})
        except Exception:
            pass

    def stop_capture(self):
        self.stop_flag = True
        try:
            self.cdp.send("Page.stopScreencast")
        except Exception:
            pass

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


class CDP:
    def __init__(self, url):
        self.ws = websocket.create_connection(url, timeout=180)
        self.id = 0
        self.on_screencast = None
        self._thread = threading.Thread(target=self._reader, daemon=True)
        self._thread.start()

    def _reader(self):
        while True:
            try:
                msg = json.loads(self.ws.recv())
            except Exception:
                return
            if msg.get("method") == "Page.screencastFrame":
                if self.on_screencast:
                    self.on_screencast(msg["params"]["data"])

    def send(self, method, params=None):
        self.id += 1
        self.ws.send(json.dumps({"id": self.id, "method": method, "params": params or {}}))
        deadline = time.time() + 120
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
