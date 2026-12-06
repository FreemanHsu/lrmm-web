# T023 原版NPC对话文本格式的有限调查
纯静态研究，独占 docs/research/npc-text-format.md、tools/research_npc_text.py、docs/tasks/T023-npc-text-delivery.md；不改公共代码或生成缓存，不实服/控制台。
真实dbbbf37网页已收到281菜单（var/npc-live/report.json，menu_received.npc_session.dialog.text/options），网页当前纯textContent显示含@/@@的脚本文字，截图var/npc-live/menu.png。需要确认原EXE A7菜单路径中这些字符是否换行/段落/其它控制符，原版文本布局/颜色/可点击范围的最小语义；不要按常见游戏猜，不执行HTML。
必读 docs/research/npc-dialog.md、gateway/npc.py、web/npc-ui.js、原客户端反汇编。281原始Lua字节码已在T014静态解码，研究工具--quest281；当前现服125Lua清单匹配。
目标有限：明确有依据的控制符语义、字面转义/GB18030边界及未知；提出保持raw text同时产生安全DOM行/段的转换契约与真实样本期望。若@仅普通字符必须明确，不为美观擅改。选定源码/机器码锚点永久归档，工具区分archive-only和完整源验证。不得打开原Windows客户端/用户应用或影响主agent当前实服恢复测试。交付3文件后结束，无需提交。
