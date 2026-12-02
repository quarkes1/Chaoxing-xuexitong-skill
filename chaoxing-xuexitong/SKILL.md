---
name: chaoxing-xuexitong
description: Use when a user asks to inspect, prepare, upload, submit, or verify homework in the Chaoxing Xuexitong (超星学习通) Android app via ADB, especially when answers must be continuous handwritten A4 page images with handwritten mathematical symbols.
---

# 学习通手写作业

1. 先核对本轮范围。区分查看、制稿、上传和正式提交。用户只要求查看或预览时，在相应阶段结束。已经授权提交时，无需为同一次提交再次确认。只处理用户指定的课程和作业。
2. 用 [ADB 与学习通操作](references/adb-workflow.md) 找到课程及作业。重名课程都要查看任务列表。记录作业次数、题数、状态、提交期限和答题栏结构。已结束但仍显示「开始答题」或「继续答题」时，可以按授权尝试补交。当前页面只有「查看详情」时，保留修正版并报告编辑入口状态。
3. 逐题核对完整题面与公式。公式位图可能比文字后加载，留空时先等它显示再取图。教材题号要核对用户给出的版本。算出并复核数值、符号、单位和定义域。题面有矛盾或未定义项时，按原文给出反例或条件性结论。
4. 按 [手写排版与字形检查](references/rendering.md) 生成 A4 JPG。默认用紧凑行距，保留题号和必要推导。选择题只填选项。多题连续排版，允许跨页。根据字形检查表和实际 JPG 核对希腊字母、上下标、负号、积分号及所有公式的清晰度。
5. 按页序上传原图。整份作业只有一个答题栏时，按顺序附上所有页。每题都有答题栏时，把页码映射对应的整页图附上。同一页可复用到多个答题栏，题目跨页时附上涉及的页。答题卡应与题数相符，附件预览应与所在题号匹配。
6. 正式提交后核对提示和作业列表中的持久状态。若有失败、超时或返回页不明，先重新读取状态再决定重试。分别报告已提交的作业、可见状态和仍待完成的事项。
