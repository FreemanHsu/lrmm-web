# T024 A7安全文本投影
基线1a3c727；依赖已交付T023报告。主agent授权直接共享checkout严格文件归属（没有并行修改同文件）。
目标：实现已证明@换行，保留原ID/raw字符串/安全DOM，严格GB18030解码有效性明确记录，invalid保持字面回退。
必读：docs/CONTRACTS.md、docs/research/npc-text-format.md、gateway/npc.py、web/npc-ui.js、相关现有测试。
独占可改：gateway/npc.py、web/npc-ui.js、tests/unit/test_npc.py（若实际已有文件名不同先告知）、tests/js/test_npc_ui.js；可新建tests/unit/test_npc_text.py；docs/tasks/T024-npc-text-delivery.md。不改index/standalone/entry/其它文件。
接口：items每项增加text_encoding_valid(bool)；顶层同名来自首项（empty true）；原text/items/options字段不删。UI通过该明确标记决定替换，不含标记旧fixture可字面回退。按钮style.whiteSpace='pre-wrap'，正文已有CSS可用。不得从文本授予choice权限。
测试：合法GB18030尾字节40、@@、非法字节、原281正文、HTML字面、多行按钮仍提交原ID、防迟到流程不回归。仅离线；无游戏/控制台/进程/缓存权。不提交公共checkout，由主agent集成。
交付实现、测试结果、限制与文件列表。子任务仅待验收。
