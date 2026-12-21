# -*- coding: utf-8 -*-
"""voice_demo.py —— W14 语音三段链路的本机服务（TTS 朗读 + ASR 输入 + 打断）。

讲义第六节把「发出声音」分成三级：
    L0 能说   回答自动朗读（TTS）+ 播放/停止按钮
    L1 能听   麦克风 + VAD 分段 + ASR 转写上屏
    L2 能打断 barge-in：说话即停、听新问题、状态回退
以及一句话的延迟链：
    VAD 判停 → ASR 转写 → LLM 推理 → TTS 首包 → 播放
「任何一环慢，用户都觉得『它没在听我说话』。」

本机实现（本仓库没有云端密钥，所以走本机链路）：
    TTS  → edge-tts（微软 Edge 云端语音服务，**非开源，必须披露**）
    ASR  → faster-whisper small（MIT，本机离线）
    LLM  → W6 的 llm.py（本地 Ollama 优先）
    VAD  → 前端 Web Audio 的 RMS 音量阈值（浏览器侧，零延迟）

只依赖标准库 + faster-whisper + edge-tts，不引 Flask。

用法：
    python voice_demo.py            # 起服务，浏览器打开 http://127.0.0.1:8765
    python voice_demo.py --port 8766
"""
import base64
import io
import json
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import weekpath  # noqa: E402

weekpath.load_env()

# 延迟链的实测口径（讲义 8.1 通用基线）
BASELINE = {
    "打断响应_ms": 300,     # 说话到停止播放
    "判停到文本_ms": 1200,  # VAD 判停 → 文本上屏
}

_model = None
_model_lock = threading.Lock()


def get_asr():
    """faster-whisper（MIT）懒加载：第一次调用才载入模型。"""
    global _model
    with _model_lock:
        if _model is None:
            from faster_whisper import WhisperModel
            size = os.getenv("LOCAL_ASR_MODEL", "small")
            path = os.path.join(HERE, "models", "faster-whisper-" + size)
            if not os.path.isdir(path):
                raise RuntimeError("ASR 模型未下载，请先运行：python fetch_whisper.py small")
            _model = WhisperModel(path, device="cpu", compute_type="int8")
    return _model


def do_asr(audio_bytes, filename="speech.wav"):
    """音频 → 文本 + 词级时间戳。"""
    tmp = os.path.join(HERE, "_tmp_" + filename)
    with open(tmp, "wb") as f:
        f.write(audio_bytes)
    try:
        model = get_asr()
        segments, info = model.transcribe(tmp, language="zh", word_timestamps=True)
        segments = list(segments)
        return {
            "text": "".join(s.text for s in segments).strip(),
            "duration": round(info.duration, 2),
            "words": [{"w": w.word, "s": round(w.start, 2), "e": round(w.end, 2)}
                      for s in segments for w in (s.words or [])],
        }
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def do_tts(text, voice="zh-CN-XiaoxiaoNeural", rate="-8%"):
    """文本 → 音频（edge-tts：微软 Edge 云端语音服务，非开源）。"""
    import asyncio
    import edge_tts

    async def go():
        buf = io.BytesIO()
        c = edge_tts.Communicate(text, voice, rate=rate)
        # edge_tts.Communicate.save 只写文件，这里用流式接口拿字节
        audio = b""
        async for chunk in c.stream():
            if chunk["type"] == "audio":
                audio += chunk["data"]
        return audio

    audio = asyncio.run(go())
    return audio


def do_llm(text):
    """W6 双引擎点评。"""
    try:
        sys.path.insert(0, os.path.join(ROOT, "week06_双引擎"))
        from llm import LLM
        prompt = ("请按口语流利度框架点评这段转写文本：\n%s\n\n"
                  "请给出：①流利度评分（1–5）②3 个具体问题 ③2 条改进建议。"
                  "若涉及水平判定，请标注【需教师复核】。" % text)
        return LLM().ask(prompt, prefer="local", max_tokens=600)
    except Exception as e:
        return "[点评不可用：%s]\n转写原文：%s" % (str(e)[:100], text)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *a):
        sys.stderr.write("[voice_demo] " + (fmt % a) + "\n")

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # 注意顺序：API 路径必须先判，否则会被首页的 startswith("/") 吃掉
        if self.path.startswith("/api/baseline"):
            self._send(200, json.dumps(BASELINE, ensure_ascii=False))
        elif self.path.startswith("/api/health"):
            self._send(200, json.dumps({
                "asr_model_ready": os.path.isdir(os.path.join(
                    HERE, "models", "faster-whisper-" + os.getenv("LOCAL_ASR_MODEL", "small"))),
                "tts": "edge-tts（微软 Edge 云端语音服务，非开源）",
            }, ensure_ascii=False))
        elif self.path.startswith("/"):
            with open(os.path.join(HERE, "voice_demo.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        else:
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))

    def do_POST(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        try:
            payload = json.loads(raw.decode("utf-8"))
        except Exception:
            payload = {}

        if self.path.startswith("/api/asr"):
            t0 = time.time()
            audio_b64 = payload.get("audio") or ""
            data = base64.b64decode(audio_b64)
            r = do_asr(data, payload.get("filename") or "speech.wav")
            r["asr_ms"] = int((time.time() - t0) * 1000)
            if payload.get("review"):
                t1 = time.time()
                r["review"] = do_llm(r["text"])
                r["llm_ms"] = int((time.time() - t1) * 1000)
            self._send(200, json.dumps(r, ensure_ascii=False))

        elif self.path.startswith("/api/tts"):
            t0 = time.time()
            text = payload.get("text") or ""
            audio = do_tts(text, payload.get("voice") or "zh-CN-XiaoxiaoNeural",
                           payload.get("rate") or "-8%")
            self._send(200, json.dumps({
                "audio": base64.b64encode(audio).decode(),
                "bytes": len(audio),
                "tts_ms": int((time.time() - t0) * 1000),
                "source": "edge-tts（微软 Edge 云端语音服务，非开源）",
            }, ensure_ascii=False))

        else:
            self._send(404, json.dumps({"error": "not found"}, ensure_ascii=False))


def main(argv):
    port = 8765
    if "--port" in argv:
        port = int(argv[argv.index("--port") + 1])
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print("=" * 62)
    print(" 语音三段链路 demo（讲义第六节 L0/L1/L2）")
    print(" 打开： http://127.0.0.1:%d" % port)
    print(" 麦克风需要浏览器授权；若用 localhost 之外的地址需要 HTTPS")
    print("=" * 62)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
