#!/bin/sh
# ============================================================
#  一条命令同时推送到 GitHub 与 Gitee
#  用法：  sh tools/push_all.sh [分支名]   （默认 main）
#  前提：  Gitee 私人令牌已写入
#          C:\Users\shenj\AppData\Local\Temp\gitee_token.txt
#          （PowerShell：Get-Clipboard | Set-Content -Encoding ascii
#            C:\Users\shenj\AppData\Local\Temp\gitee_token.txt）
#
#  说明：  本机走直连更稳（系统代理 127.0.0.1:3067 对 github.com 的
#          TLS 握手会报 unexpected eof），所以统一关闭代理并用 openssl
#          后端；如果你的网络必须走代理，把 GITOPTS 里的 http.proxy=
#          删掉即可。
# ============================================================
set -e
cd "$(dirname "$0")/.."
BRANCH="${1:-main}"
ROOT="$(pwd)"
GITOPTS="-c http.proxy= -c http.sslBackend=openssl"

echo "=== 1/2  推送到 GitHub (origin) ==="
GIT_ASKPASS="$ROOT/tools/github_askpass.sh" GIT_TERMINAL_PROMPT=0 \
  git $GITOPTS push origin "$BRANCH"

echo "=== 2/2  推送到 Gitee (gitee) ==="
GIT_ASKPASS="$ROOT/tools/gitee_askpass.sh" GIT_TERMINAL_PROMPT=0 \
  git $GITOPTS push gitee "$BRANCH"

echo "=== 校验：三个 SHA 必须一致 ==="
echo -n "本地 HEAD      : "; git rev-parse HEAD
echo -n "GitHub origin/ : "; GIT_ASKPASS="$ROOT/tools/github_askpass.sh" GIT_TERMINAL_PROMPT=0 \
  git $GITOPTS ls-remote origin "refs/heads/$BRANCH" | cut -f1
echo -n "Gitee gitee/   : "; GIT_ASKPASS="$ROOT/tools/gitee_askpass.sh" GIT_TERMINAL_PROMPT=0 \
  git $GITOPTS ls-remote gitee "refs/heads/$BRANCH" | cut -f1
