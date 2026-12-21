# -*- coding: utf-8 -*-
"""fetch_whisper.py —— 手动拉取 faster-whisper 模型文件到本地。

为什么不用 `WhisperModel("small")` 直接下：
    huggingface_hub 走的是 `api/models/...` 接口，镜像站对匿名请求有速率限制
    （实测 429 Too Many Requests），而 `resolve/main/<file>` 这条**文件直连**路径不受限。
    所以这里自己把文件抓到本地目录，再让 WhisperModel(本地路径) 加载。

用法：
    python fetch_whisper.py small          # 下 small（约 500MB）
    python fetch_whisper.py base           # 下 base（约 150MB，更快）
模型许可：faster-whisper 是 MIT（代码），权重 Systran/faster-whisper-* 也是 MIT。
"""
import os
import sys

import requests

MIRROR = os.getenv("HF_ENDPOINT", "https://hf-mirror.com")
REPOS = {
    "tiny": "Systran/faster-whisper-tiny",
    "base": "Systran/faster-whisper-base",
    "small": "Systran/faster-whisper-small",
    "medium": "Systran/faster-whisper-medium",
}
# faster-whisper 的 CTranslate2 格式模型需要的文件
# 注意：vocabulary.txt 必需（tokenizer.json 不含词表），preprocessor_config.json 可选
FILES = ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]


def fetch(size, dest_root):
    repo = REPOS[size]
    dest = os.path.join(dest_root, "faster-whisper-" + size)
    os.makedirs(dest, exist_ok=True)
    s = requests.Session()
    s.trust_env = False
    for fn in FILES:
        out = os.path.join(dest, fn)
        if os.path.exists(out) and os.path.getsize(out) > 0:
            print("  已有 %-26s %8.1f MB" % (fn, os.path.getsize(out) / 2**20))
            continue
        url = "%s/%s/resolve/main/%s" % (MIRROR, repo, fn)
        print("  下载 %-26s ..." % fn, end="", flush=True)
        try:
            with s.get(url, stream=True, timeout=120) as r:
                if r.status_code != 200:
                    print("失败 HTTP %d" % r.status_code)
                    return None
                total = int(r.headers.get("content-length") or 0)
                done = 0
                with open(out, "wb") as f:
                    for chunk in r.iter_content(chunk_size=1 << 20):
                        f.write(chunk)
                        done += len(chunk)
                print("完成 %8.1f MB" % (done / 2**20))
        except Exception as e:
            print("失败 %s" % str(e)[:80])
            return None
    return dest


if __name__ == "__main__":
    size = sys.argv[1] if len(sys.argv) > 1 else "small"
    root = sys.argv[2] if len(sys.argv) > 2 else "models"
    print("拉取 faster-whisper %s ← %s" % (size, MIRROR))
    d = fetch(size, root)
    print("模型目录：", d)
