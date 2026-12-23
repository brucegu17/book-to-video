# 工程与验收

## 输入格式

在新项目写 lesson.json。下例只演示一屏，正式使用补齐整篇。按书的结构组织约 8 至 14 屏。不要复制某本书的论点到别的书。

```json
{
  "book":"示例书名",
  "author":"作者姓名",
  "coverage":"版次、原文链接或文件名，已读及受限范围",
  "outline":["先问钱从哪儿来","再追踪钱到哪里去"],
  "promotion":["第一句提出问题。","第二句点出这本书怎样解释。"],
  "tags":["书名","主题","三分钟讲书"],
  "scenes":[{
    "label":"收支循环",
    "question":"工资怎样转一圈？",
    "basis":"填写实际章节和定位。这里仅为格式示范。",
    "lines":["企业雇人生产，","把工资发给员工。","员工拿钱去买东西，","钱又回到企业手里。"],
    "rows":[[[1,"企业","","蓝"],[2,"员工","发工资","蓝"]]],
    "back":[3,"消费付款"],
    "note":[4,"工资也是购买力"]
  }]
}
```

- lines 每项一条单行纯文字 SRT，通常 7 至 16 个字，最多 20 个全角宽度，保留自然标点和英文空格。别拆人名、主谓、否定词或数值单位。整稿去换行后必须与各行拼接相同。
- rows 每屏 1 至 2 行，每行 2 至 3 个节点。节点依次填出场点、框内概念、来自前框的箭头文字、颜色。起点箭头文字留空。框内最多 7 个汉字。三框的箭头标签最多 5 个汉字，两框最多 10 个。标签以半角问号开头会画虚线且去掉标记。蓝、绿、橙、墨可用。
- 出场点从本屏第 1 条字幕起算，2.4 表示第 2 条持续时长的 40%。同一行递增。开场尽早画第一框，每一句推进、解释或停留在眼下的关系。不要提前给结论。back 是可选的回流箭头，只适合一行两框。note 是可选的短结论，最多 18 字，格式均为 [出场点,文字]。
- 一页超载就拆页。优先用条件、因果、对比、收支回路，疑问不可画成确定的因果。另有特殊图形需求时在项目副本调整 scripts/board.py，保留共用时间轴，不动用户原工程。

## 执行

将 B 设为本技能绝对路径。命令都从项目目录运行。先写完整输入，再按用户已批准的阶段执行。输出目录必须是新路径。

```sh
B="$HOME/.codex/skills/book-to-video"
python3 "$B/scripts/build.py" lesson.json --out 分镜审阅
python3 "$B/scripts/build.py" lesson.json --out 样片01 --preview --render
python3 "$B/scripts/build.py" lesson.json --out 成片01 --render
python3 "$B/scripts/verify.py" 成片01
```

文字预检只用 Python 3.10+ 标准库，HTML 需渲染时才复制 GSAP。实际渲染需 node、ffmpeg（含 libx264）、ffprobe、中文字体、Remotion CLI 与 React，以及 HyperFrames CLI 与 GSAP（含 DrawSVGPlugin）。采用已有依赖，先验证能执行。不要为配音下载任何模型。

用户级渲染环境位于 ~/.local/share/book-to-video/runtime/，子目录 remotion 与 hyperframes 各有独立的 package.json、package-lock.json 和 node_modules。无需原视频项目。Remotion 使用自身的浏览器，HyperFrames 可使用用户级浏览器缓存。Node、FFmpeg 和 FFprobe 应能在 PATH 中找到。

依赖按命令参数 --remotion-root 或 --hf-root、环境变量 BTV_REMOTION_ROOT 或 BTV_HF_ROOT、~/.config/book-to-video/paths.json 同名键、用户级默认目录依次定位。显式指定的参数或环境变量优先且不回退。不自动查找当前项目的 node_modules。换机器后需另外配置运行环境，技能压缩包不包含这些依赖。出错时检查渲染记录目录的日志。

工程/lesson.json 是可编辑内容。工程/assets/Header.tsx 和工程/scripts/board.py 可改样式。修改工程副本后运行 python3 工程/scripts/build.py 工程/lesson.json --out 新版 --render。timeline.json、工程根下的 Header.tsx 和 board/index.html 为构建产物。每次都从输入生成，避免只改其中一个。分享工程时保留 scripts、assets 和讲稿，不带 node_modules、私有原书或帐号信息。

## 验收与后期

- 全片 180 秒，预览只截前 30 秒。样片讲稿和分镜保留全文，SRT 仅为预览区间。时间按字数和标点停顿估算到帧。使用 30 fps，1080p，H.264。画面分为页眉 218 像素、板书 670 像素、下方留白 192 像素。
- 检查验收.json 和板书总览.jpg。自动检查帧数、解码、无额外音轨或字幕流、字幕顺序及与原稿一致性，逐帧抽检底部留白亮度。仍需看翻页、中文字体、字框相交、动作先后、最后一个结论的停留。分配箭头必须有明确起点与终点。
- 交付 MP4 加 SRT。只导入一份字幕，不重复识别，不叠加原有硬字幕。剪映配音完成后，抽听开头、中间、结尾和最长句，按实际声音调整。若有累计偏移，先按实声重新安排时间轴，再按同一时间表重出板书和字幕。用户另行要求操作剪映时再进入相应流程。

## 朋友圈交付

新项目在 lesson.json 增加 moments 和 moments_tags，按[朋友圈规则](editorial.md#朋友圈)独立撰写。构建时输出朋友圈文案.txt，原有视频号文案照常保留。旧项目省略这两个字段时沿用 promotion 和 tags。已有成片只写文案时不用重建。

```json
{
  "moments": ["工资省下来了，谁来买机器生产的东西？", "用三分钟分享《最后的经济形态》里这个值得想一想的问题。"],
  "moments_tags": ["读书分享", "AI时代", "最后的经济形态"]
}
```
