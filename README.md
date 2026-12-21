# 三分钟讲透一本书 · book-to-video

把中文书籍、长文或已审定的讲稿，做成一段 180 秒的无声动态板书视频和独立 SRT。适合在剪映里继续配音、调整字幕样式。

## 使用

在 Codex 对话中提供原文或文件路径，再输入

> 用 $book-to-video 把这本书做成三分钟动态板书，先给我大纲和讲稿。

默认分阶段确认讲稿、分镜、30 秒样片和全片。也可以明确要求自主完成。讲稿为 660 至 700 个汉字。逐章注明依据和阅读缺口，区分原书观点与讲解举例。

Remotion 绘制章节页眉，HyperFrames 与 GSAP 逐步绘制关系图，FFmpeg 合成 1920 × 1080、30 fps 的无声视频。底部给字幕预留 192 像素。视频和字幕使用同一条估算时间轴，剪映配音后需按实际语速复核。

## 在 macOS 上安装

准备 Python 3.10+、Node.js 22 或以上版本、npm、含 libx264 的 FFmpeg、FFprobe 和中文字体。安装需要访问 npm，首次渲染可能还需要下载浏览器。使用有访问权的 GitHub 账号执行

```sh
gh repo clone brucegu17/book-to-video
cd book-to-video
bash install.sh
```

安装后重新加载 Codex 技能。技能默认位于 `~/.codex/skills/book-to-video`，设置了 CODEX_HOME 时使用其 skills 子目录。渲染依赖按锁文件安装到 `~/.local/share/book-to-video/runtime/`。安装脚本保留已有技能，遇到不匹配的依赖会停止。运行时无需保留仓库或任何旧视频项目。

已有本机配置可在 `~/.config/book-to-video/paths.json` 指定路径。新安装无需配置。若本机自定义过路径，请核对是否仍指向有效目录。

## 手动构建与验证

根据[工程规则](references/production.md)准备完整的 lesson.json。以下命令从新书的工作目录运行，分别输出到新目录。

```sh
B="${CODEX_HOME:-$HOME/.codex}/skills/book-to-video"
python3 "$B/scripts/build.py" lesson.json --out preview --preview --render
python3 "$B/scripts/build.py" lesson.json --out final --render
python3 "$B/scripts/verify.py" final
```

交付物包括无声 MP4、UTF-8 SRT、讲解词、分镜与依据、两句视频号文案、可编辑工程、板书总览和验收记录。剪映中只导入一次 SRT。不会生成音轨或将逐句字幕烧入画面。

仓库包含技能源码与依赖清单。个人书稿、示例视频、浏览器和第三方依赖二进制文件均不随仓库分发。

- [技能入口](SKILL.md)
- [原文核对与写作方法](references/editorial.md)
- [输入格式和验收规则](references/production.md)
