# T023 交付：NPC文本格式有限静态调查

完成日期：2026-12-06。

- `docs/research/npc-text-format.md`：A7调用链、原版 `@ → CRLF` 证据、`@@` 两次换行、无字面转义、编码边界、布局/颜色/点击的最低可证范围、安全DOM契约与281实际样本。
- `tools/research_npc_text.py`：独立标准库静态工具，内嵌机器码/反汇编/PE导入/脚本字节/真实菜单，明确区分 archive-only 与 full-source，不依赖临时目录才能阅读关键证据。
- 本交付单。

验证：`python3 -B tools/research_npc_text.py --archive-only`、`--full-source`、`--archive-only --excerpts` 通过；传入不匹配源文件时 full-source 失败。T014 `python3 -B tools/research_npc_dialog.py --quest281` 静态检查通过。

关键结论：`421390` 在 `CharNextA` 单字节字符边界将 `0x40` 扩展为 `0d0a`；正文与合并选项均调用它。281正文显示为姓名行、欢迎行、空行、说明行（说明可自动折行）。选项保留六个原ID2..7，关闭为本地动作。网页不能用字节替换破坏GB18030，也不能按行重新编号选项。

未改生产实现或缓存，未运行客户端/浏览器/实服/控制台，未发包、未提交。当前网关替换解码不提供编码有效性，报告明确提出安全回退；原版ACP、像素布局、完整鼠标命中和异常多行选项仍未动态验证。有限研究已完成，不继续扩大调查范围。
