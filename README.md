# 三分钟讲透一本书 · book-to-video

把中文书籍、长文或已审定的讲稿，做成一段 180 秒的无声动态板书视频和独立 SRT。也支持按剪映实声调整画面、生成无框动态关键词字幕，并提供两句话的朋友圈文案和关键词。

## English video workflow · 英文视频

Create a 30-second narrated preview, then continue from the approved recording. The [English workflow](references/english.md) covers script adaptation, timed diagrams, word-level captions, two narrated MP4s, SRT and X post copy. The local finishing script requires an existing timed board, audio and reviewed cues. Voice generation and transcription are separate.

> 用 $book-to-video 将这期制作分享改成全英文。保留第一人称和动态板书，用明快的美式男声，先做 30 秒样片，确认后再做全片。另给 X 英文文案。

英文版使用与技能相同的安装方式。合轨脚本另外需要 Pillow（在所用 Python 环境运行 `python3 -m pip install Pillow`）和 Arial Bold 或指定的英文字体。可选配音与识别服务按本机可用情况选择。公开仓库不含原声、账号信息和旧项目。

## 中文版使用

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

交付物包括无声 MP4、UTF-8 SRT、讲解词、分镜与依据、两句视频号文案、可编辑工程、板书总览和验收记录以及独立的朋友圈文案。无声版在剪映中只导入一次 SRT。

[阳光课堂有声流程](references/speech.md)另需剪映和 jianying-create。配音在剪映完成，按实际词级时间生成带动态划线的画面，合轨时无需重复添加字幕。

仓库包含技能源码与依赖清单。个人书稿、示例视频、浏览器和第三方依赖二进制文件均不随仓库分发。

- [技能入口](SKILL.md)
- [原文核对与写作方法](references/editorial.md)
- [输入格式和验收规则](references/production.md)
