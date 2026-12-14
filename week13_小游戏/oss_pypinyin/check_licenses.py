# -*- coding: utf-8 -*-
"""check_licenses.py —— 核实 pypinyin 及其数据源的许可证（作业 4 的核心考点）。

为什么必须查上游而不是只信 pip 的元数据：
  讲义 9.3 硬线一：仓库首页那个 License 徽标只说的是**代码**。
  pypinyin 包里还塞了两个大数据文件（phrases_dict.json / pinyin_dict.json），
  它们来自另外两个仓库，各自有各自的许可证。
  所以这里分别查三个仓库的 LICENSE 文件，原文摘出关键句。
"""
import json
import subprocess
import urllib.request

REPOS = [
    ("mozillazg/python-pinyin", "pypinyin 本体（代码）"),
    ("mozillazg/pinyin-data", "单字读音数据（pinyin_dict.json 的来源）"),
    ("mozillazg/phrase-pinyin-data", "词组读音数据（phrases_dict.json 的来源）"),
]


def token():
    p = subprocess.run(["git", "-c", "http.proxy=", "credential", "fill"],
                       input=b"protocol=https\nhost=github.com\n\n", capture_output=True)
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    return None


def api(path):
    req = urllib.request.Request("https://api.github.com" + path)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", "license-check")
    tok = token()
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    rows = []
    for repo, desc in REPOS:
        info = api("/repos/" + repo)
        lic = info.get("license") or {}
        print("=" * 70)
        print("%s  (%s)" % (repo, desc))
        print("  许可证: %s | %s" % (lic.get("spdx_id"), lic.get("name")))
        print("  最近更新: %s | star: %s" % (info.get("pushed_at"), info.get("stargazers_count")))
        # 取 LICENSE 原文的头部
        try:
            content = api("/repos/%s/contents/LICENSE" % repo)
            import base64
            text = base64.b64decode(content["content"]).decode("utf-8", "replace")
            first = " ".join(text.split())[:180]
            print("  LICENSE 首段: %s" % first)
        except Exception as e:
            print("  取 LICENSE 失败: %s" % str(e)[:60])
        rows.append({
            "repo": repo, "desc": desc,
            "license": lic.get("spdx_id"), "name": lic.get("name"),
            "pushed_at": info.get("pushed_at"),
        })
    print("=" * 70)
    print(json.dumps(rows, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
