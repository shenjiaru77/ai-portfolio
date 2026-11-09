# -*- coding: utf-8 -*-
"""
W6 双引擎封装：LocalEngine（本地 Ollama）+ APIEngine（云端）+ LLM 统一入口

用法：
    from llm import LLM
    print(LLM().ask("给《愚公移山》出一道HSK4阅读题", prefer="local"))
    print(LLM().ask("设计一份完整教案", prefer="api"))

设计原则：业务代码只认 llm.ask()，换引擎只改一个参数。
"""
import os
import re
import sys
import time

import requests
import openai
from dotenv import load_dotenv

# 加载仓库根目录的 .env（本文件位于 week06_双引擎/）
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))


class LocalEngine:
    """本地引擎：直接 http 调 Ollama 的 /api/chat，不依赖 SDK 版本。"""

    def __init__(self, model=None):
        # 模型名不写死：换 4b 只改环境变量 LOCAL_MODEL
        self.model = model or os.getenv("LOCAL_MODEL", "qwen2.5:0.5b")
        # 地址也可配：默认本机 Ollama；测试/换机器时改 OLLAMA_HOST
        self.host = os.getenv("OLLAMA_HOST", "http://localhost:11434").rstrip("/")

    def ask(self, prompt, temperature=0.7, max_tokens=800):
        session = requests.Session()
        session.trust_env = False  # 机房/校园网代理会把 localhost 也送去代理
        # 超时可配：默认 60 秒够 0.5b 用；换更大的本地模型（如 1.5b）在 8GB 纯 CPU 上
        # 生成会明显变慢，用 LOCAL_TIMEOUT=180 放宽，避免「模型还没答完就被掐断」。
        timeout = int(os.getenv("LOCAL_TIMEOUT", "60"))
        r = session.post(
            self.host + "/api/chat",
            json={
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "options": {"temperature": temperature, "num_predict": max_tokens},
                "stream": False,
            },
            timeout=timeout,  # 首次装载模型可能要 30 秒，不设超时会永久卡住
        )
        r.raise_for_status()  # 模型名打错返回 404，让错误当场暴露
        return r.json()["message"]["content"]


class APIEngine:
    """云端引擎：OpenAI 兼容接口（MiniMax / DeepSeek 两家通用）。

    选哪家不用改代码：看 .env 里有哪把密钥 —— 有 DEEPSEEK_API_KEY 就走 DeepSeek，
    否则走 MINIMAX_API_KEY；也可用 API_PROVIDER / API_BASE_URL / API_MODEL 显式指定。
    上层 llm.ask() 一行都不用动 —— 这就是封装的收益。
    """

    # 名字: (base_url, model, 密钥环境变量名)
    PROVIDERS = {
        "deepseek": ("https://api.deepseek.com/v1", "deepseek-chat", "DEEPSEEK_API_KEY"),
        "minimax": ("https://www.minimax.cn/v1", "MiniMax-M2.7", "MINIMAX_API_KEY"),
    }

    def __init__(self):
        self.client = None  # 先不建客户端！
        name = (os.getenv("API_PROVIDER", "").strip().lower()
                or self._pick_provider())
        base, model, key_env = self.PROVIDERS.get(name, self.PROVIDERS["minimax"])
        self.name = name
        self.base_url = os.getenv("API_BASE_URL", base)
        self.model = os.getenv("API_MODEL", model)
        self.key_env = key_env

    @classmethod
    def _pick_provider(cls):
        """按 .env 里实际配了哪把密钥来选，占位符不算。"""
        for name in ("deepseek", "minimax"):
            key = os.getenv(cls.PROVIDERS[name][2], "").strip()
            if key and not key.startswith("sk-xxxx"):
                return name
        return "minimax"

    def _ensure_client(self):
        if self.client is None:
            key = os.getenv(self.key_env, "").strip()
            if not key or key.startswith("sk-xxxx"):
                raise RuntimeError("未配置有效的 %s" % self.key_env)
            self.client = openai.OpenAI(base_url=self.base_url, api_key=key)

    def ask(self, prompt, temperature=0.7, max_tokens=None):
        self._ensure_client()  # 第一次真调用才建客户端
        if max_tokens is None:
            # 云端写答案不受本地显存限制，默认给宽一点，避免长答案被截断
            max_tokens = int(os.getenv("API_MAX_TOKENS", "1500"))
        r = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        content = r.choices[0].message.content
        # 推理型模型会带 <think>...</think> 思考标签，去掉只留回答
        return re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()


# ==================== 作业 1：失败重试（最多 2 次再回退） ====================
# 三选一里为什么选「重试」而不是「多轮对话」或「费用打印」：
#   双引擎的核心承诺是「打不死」。真实课上最常见的失败不是模型答错，
#   而是网络抖一下、Ollama 刚启动还没就绪——这类瞬时错误重试一次往往就恢复。
#   多轮对话会改变 ask() 的接口语义（要传 messages 历史），费用打印更适合放到 W7 之后，
#   所以先把「瞬时失败自动重试」做扎实。
RETRY_TIMES = 2           # 每个引擎最多尝试 2 次（1 次正式 + 1 次重试）
RETRY_DELAY_SECONDS = 1   # 两次尝试之间等 1 秒，避免瞬间连打

# 只对「瞬时错误」重试：连接失败、超时。
# 401/402/404 这类确定性错误重试没有意义（再试多少次也不会变），直接回退。
TRANSIENT_ERRORS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
    openai.APITimeoutError,
    openai.APIConnectionError,
)


class LLM:
    """统一入口：ask(prompt, prefer='local'|'api')，失败自动切换到另一边。"""

    def __init__(self, local_model=None):
        self.local = LocalEngine(local_model)
        self.api = APIEngine()

    def _try_engine(self, engine, prompt, **kw):
        """对一个引擎做最多 RETRY_TIMES 次尝试；瞬时错误才重试，确定性错误立即抛出。"""
        last = None
        for attempt in range(1, RETRY_TIMES + 1):
            try:
                return engine.ask(prompt, **kw)
            except Exception as e:
                last = e
                print("[第 %d/%d 次尝试失败] %s: %s"
                      % (attempt, RETRY_TIMES, type(e).__name__, e))
                # 确定性错误不重试；瞬时错误且还有次数才等待重试
                if isinstance(e, TRANSIENT_ERRORS) and attempt < RETRY_TIMES:
                    time.sleep(RETRY_DELAY_SECONDS)
                else:
                    break
        raise last

    def ask(self, prompt, prefer="local", **kw):
        # prefer='local' → 先本地后云端；prefer='api' → 先云端后本地
        first, second = (self.local, self.api) if prefer == "local" else (self.api, self.local)
        try:
            return self._try_engine(first, prompt, **kw)
        except Exception as e:
            # 三纪律：不吞异常、打印切换原因、返回真实结果
            print("[首选引擎失败，自动切换] %s: %s" % (type(e).__name__, e))
            return self._try_engine(second, prompt, **kw)


if __name__ == "__main__":
    q = " ".join(sys.argv[1:]) or "给《愚公移山》出一道HSK4阅读题"
    prefer = os.getenv("PREFER", "local")
    ans = LLM().ask(q, prefer=prefer)
    print("\n--- 回答 ---")
    print(ans)
