# T024 A7 安全文本投影交付

日期：2026-12-06。基线 `1a3c727b8b6520becd77a2d943f6bf9a4777b1ad`，共享 checkout `/Users/jun/Repos/lrmm-web`。状态：实现及有限离线验证完成，待主 agent 集成验收；未提交。

## 实现

- `gateway/npc.py` 对每项原始 NUL 文本先做严格 GB18030 解码；成功返回 `text_encoding_valid: true`，失败沿用替换解码原行为并返回 `false`。空串有效；合法编码的 U+FFFD 仍有效，标记不靠字符猜测。顶层标记来自首项，空菜单为 true。
- 原 `text/items/options` 和每项 ID 保留。网关不转换 `@`，UI 不改写收到的原始字符串。当前协议没有独立 `raw_text` 字段，原始解码字符串继续存放于这些既有 text 字段，不新增原始包缓存。
- `web/npc-ui.js` 仅在标记严格等于布尔 true 时，将 Unicode `@` 投影为 LF，并将 CRLF/CR/LF 统一为 LF；前后空行、连续空行及空格保留。缺标记、false 或非布尔真值都字面回退。DOM 的 `data-text-mode` 分别标记 `a7-at-lines-v1` 或 `literal-fallback`。
- 正文及按钮均使用 `textContent`，按钮设置 `style.whiteSpace='pre-wrap'`；正文沿用已有 CSS。一个服务器选项始终对应一个按钮，提交原 ID，原 capability、重复 ID、零 ID、pending/busy 和迟到响应处理不变。

## 文件归属

原授权修改 `gateway/npc.py`、`web/npc-ui.js`、`tests/unit/test_npc.py`、`tests/js/test_npc_ui.js`，新建本交付单。另由主 agent 明确追加授权，仅将 `tests/unit/test_npc_session.py:21` 的对象全等期望补入 `text_encoding_valid=True`。没有修改公共 standalone/index/navigation/entry，未改研究交付文件。

代码及测试交付 SHA256：

| 文件 | SHA256 |
|---|---|
| gateway/npc.py | a78a94dfd1ccc5fece3f6e3f14320f383ff60205f3072e56106bc394d95d6e32 |
| web/npc-ui.js | 3a89903b6732ecf9f554d8b2d26c378af75fe3a73cc0e8f0087f23927f0e0102 |
| tests/unit/test_npc.py | f0a8bd2df596408cd24aed6c6b7845a7b6b000f1bba8a6294aa37db9feb15053 |
| tests/unit/test_npc_session.py | 6ee14ea515539c4275c6849070a08214731ff68dea59ff036f6e354aa8c83d7a |
| tests/js/test_npc_ui.js | a5cb7b5d8900e3b281ca115ecceafcb006dbdccdcd0c51e5d562cf3c9d349c7f |

## 离线验证

环境：本机 Python 3.14，Node；Python 均使用 `-B`，未写 Python 字节码缓存。未启动服务或浏览器，未登录、联网、操作控制台或管理游戏/网关进程。

- 在 `tests/unit` 运行 `python3 -B -m unittest test_npc test_npc_session`：33 项通过（codec 21 项、会话 12 项）。覆盖合法 GB18030 尾字节 `81 40`、后接独立 `40`、四字节字符、合法 U+FFFD、非法字节与截断尾字节、逐项有效性、空菜单，以及原 281 文本/选项 ID 完整保留。
- 仓库根运行 `node tests/js/test_npc_ui.js`：通过。最小 DOM 测试覆盖 281 四行正文及六个仍禁用按钮、`@/@@`、前后空行、缩进、CR/LF、全角＠、反斜杠、HTML/实体字面、未知/无效编码回退；多行仍一个按钮且提交原 ID 256；重复/零 ID 仍禁用；原 flow 不变；既有 HTTP/SSE 迟到、关闭、epoch 隔离及 phase 清窗通过。
- `node --check web/npc-ui.js` 与 `git diff --check`：通过。

首次 NPC 通配测试因会话旧对象全等期望缺新增字段而失败；经上述追加授权修正后，明确文件范围的 33 项已全部通过。期间通配 `test_npc*.py` 还包含主 agent 并行新增 `test_npc_blocks.py`，出现其 fixture 缺 `map` 的错误，已报告主 agent；这不属于 T024 交付范围。未将该次通配运行写为全通过，整仓集成测试由主 agent 负责。

## 未验证范围

本任务只有纯解析、最小 DOM 和模拟会话离线验证，没有真实浏览器布局或实服验收；未验证原 Windows ACP、字体和逐像素表现。CR/LF 归一化采用 T023 建议的网页策略，不声称复刻原版全部控件行为。未授予 281 的收费选项任何新权限。
