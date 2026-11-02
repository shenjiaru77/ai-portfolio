#!/bin/sh
# ============================================================
#  GitHub 推送用的凭据回调脚本（不含任何密钥）
#  作用：把 git 的用户名/密码询问转交给系统自带的 Git Credential Manager，
#        让 push 不再弹窗提问。Gitee 那条走 tools/gitee_askpass.sh。
# ============================================================
case "$1" in
  *sername*) echo "shenjiaru77" ;;
  *) printf 'protocol=https\nhost=github.com\n\n' \
       | "/c/Program Files/Git/mingw64/bin/git-credential-manager.exe" get \
       | sed -n 's/^password=//p' ;;
esac
