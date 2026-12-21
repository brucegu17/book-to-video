#!/usr/bin/env bash
# Fresh install for macOS. Existing skill and rendering environments are untouched.
set -euo pipefail
cd "$(dirname "$0")"
skill="${CODEX_HOME:-$HOME/.codex}/skills/book-to-video"
base="$HOME/.local/share/book-to-video/runtime"
for cmd in python3 node npm ffmpeg ffprobe; do
  command -v "$cmd" >/dev/null || { echo "缺少 $cmd" >&2; exit 1; }
done
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else "需要 Python 3.10 或以上版本")'
node -e 'if(Number(process.versions.node.split(".")[0]) < 22) throw Error("请使用 Node.js 22 或以上版本")'
if [[ -e "$skill" || -L "$skill" ]]; then
  echo "已有技能，未覆盖 $skill" >&2
  exit 1
fi
for name in remotion hyperframes; do
  target="$base/$name"
  if [[ -e "$target" || -L "$target" ]]; then
    if [[ -x "$target/node_modules/.bin/$name" ]] && cmp -s "runtime/$name/package-lock.json" "$target/package-lock.json"; then
      echo "使用已有依赖 $target"
      continue
    fi
    echo "依赖目录已存在，请先检查 $target" >&2
    exit 1
  fi
  mkdir -p "$base"
  stage="$(mktemp -d "$base/.install-$name.XXXXXX")"
  cp "runtime/$name/package.json" "runtime/$name/package-lock.json" "$stage/"
  (cd "$stage" && npm ci --no-fund --no-audit && npm ls --depth=0)
  test -x "$stage/node_modules/.bin/$name"
  mv "$stage" "$target"
done
mkdir -p "$(dirname "$skill")"
mkdir "$skill"
cp -R SKILL.md agents assets references scripts "$skill/"
echo "已安装 $skill"
echo '重新加载技能后，用 $book-to-video 开始。首次渲染可能需要联网下载浏览器。'
