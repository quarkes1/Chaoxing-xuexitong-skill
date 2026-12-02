# 学习通手写作业 Skill

给 Codex 用的学习通工作流。通过 ADB 查看 Android 端的题目，把整理好的答案排成手写 A4 原图，并在用户授权下逐题附图、提交和核对状态。

## 效果展示

<p align="center">
  <img src="docs/images/handwritten-a4.jpg" alt="A4 手写样张，多个题号连续排在同一页" width="465">
</p>

<p align="center"><sub>A4 整页效果 · 李国夫手写体 · 紧凑横线行距</sub></p>

<p align="center">
  <img src="docs/images/math-detail.png" alt="公式局部，显示手写积分号、希腊字母、平方和下标" width="700">
</p>

<p align="center"><sub>公式字形放大展示 · 积分号、φ、ψ 和上下标</sub></p>

示例用的是[自编题稿](docs/demo-answers.txt)。交付图片为 1190 × 1684 像素的 A4 JPG（144 dpi）。

## 工作流

1. **查题**。用 ADB 核对课程、未交作业、题号和完整公式。
2. **排版**。每题只标题号，选择题只写选项。多题连续排在 A4 页面上，长题可直接跨页。
3. **查字形**。从两套手写字体取字形，常见上下标由手写基字生成。通过字形表和成图检查数学符号与断行。
4. **挂图与提交**。按题号与页码的映射附上对应原图，检查答题卡。提交获授权后，回到作业列表核对状态。

## 本地试用

准备 Python 3.10+ 和本地 `handwriting-gen` 项目。需要操控学习通时，再连接已允许 USB 调试的 Android 设备，并确保 `adb` 可用。

在仓库根目录运行下面两条命令即可重现样张。把 `../handwriting-gen` 换成实际项目路径，输出目录每次用新路径。

```sh
python -m pip install -r chaoxing-xuexitong/scripts/requirements.txt
python chaoxing-xuexitong/scripts/render.py docs/demo-answers.txt --handwriting-gen ../handwriting-gen --output demo-pages --glyph-sheet demo-glyphs.png
```

技能入口是 [`SKILL.md`](chaoxing-xuexitong/SKILL.md)。查看[排版与输入格式](chaoxing-xuexitong/references/rendering.md)或 [ADB 上传与核对步骤](chaoxing-xuexitong/references/adb-workflow.md)。
