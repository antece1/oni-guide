#!/bin/bash
# 把缺氧学习手册发布到 GitHub（antece1/oni-guide，公开仓库，GitHub Pages 发布 docs/）。
# 做的事：重新构建 → 同步到本地镜像 ~/.cache/oni-guide → 有变化才提交（只署 Michael）→ 推到 main。
# 不上传 raw/（Wiki 原始数据和页面全文，体积大且不需要）。
# 用法：./publish.sh        试运行（只构建和比较，不提交不推送）：DRY_RUN=1 ./publish.sh
set -e
export PATH="$HOME/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
HERE="$(cd "$(dirname "$0")" && pwd)"
REPO="antece1/oni-guide"
MIRROR="$HOME/.cache/oni-guide"
DRY_RUN="${DRY_RUN:-0}"
NAME="$(git -C "$HERE" config user.name)"
EMAIL="$(git -C "$HERE" config user.email)"

echo "① 构建网站"
python3 -I "$HERE/build.py" --check >/dev/null || { echo "❌ 章节记号检查没通过，先运行：python3 build.py --check"; exit 1; }
python3 -I "$HERE/build.py"

echo "② 准备本地镜像 $MIRROR"
if [ ! -d "$MIRROR/.git" ]; then
  rm -rf "$MIRROR"
  gh repo clone "$REPO" "$MIRROR" -- -q
fi
git -C "$MIRROR" fetch -q origin || true
if git -C "$MIRROR" rev-parse -q --verify origin/main >/dev/null; then
  git -C "$MIRROR" checkout -q -B main origin/main
else
  git -C "$MIRROR" checkout -q -B main 2>/dev/null || git -C "$MIRROR" symbolic-ref HEAD refs/heads/main
fi

echo "③ 同步文件（README、构建脚本、源文件、数据、工具、生成的网站）"
rsync -a --delete \
  --exclude '.git/' --exclude 'raw/' --exclude '__pycache__/' --exclude '.DS_Store' --exclude '*.pyc' \
  --exclude 'tools/receiver.py' \
  "$HERE/" "$MIRROR/"
cat > "$MIRROR/.gitignore" <<'EOF'
raw/
__pycache__/
*.pyc
.DS_Store
EOF

cd "$MIRROR"
git add -A
if git diff --cached --quiet; then
  echo "✅ 没有变化，不用推送"
  exit 0
fi
git diff --cached --stat | tail -3
if [ "$DRY_RUN" = "1" ]; then
  echo "（试运行：不提交、不推送）"
  git reset -q
  exit 0
fi
git -c user.name="$NAME" -c user.email="$EMAIL" commit -q -m "更新缺氧学习手册：$(date '+%Y-%m-%d %H:%M')"
git -c http.postBuffer=524288000 push -q origin main
echo "✅ 已推送到 https://github.com/$REPO"
echo "   网页（GitHub Pages 构建约 1 分钟）：https://antece1.github.io/oni-guide/"
