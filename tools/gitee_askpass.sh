#!/bin/sh
# Gitee 推送认证脚本：用户名固定，密码 = Gitee 私人令牌
# 令牌本体放在系统临时目录，不进仓库（.env / 令牌文件均不提交）
TOK="${GITEE_TOKEN_FILE:-/c/Users/shenj/AppData/Local/Temp/gitee_token.txt}"
case "$1" in
  *sername*) echo "shenjiaru" ;;
  *) tr -d '\r\n' < "$TOK" ;;
esac
