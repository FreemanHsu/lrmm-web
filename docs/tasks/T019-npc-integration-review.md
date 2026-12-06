# T019 通用NPC集成独立复核
当前主工作树 HEAD081fe82 + 未提交集成；共享目录只读，独占docs/tasks/T019-npc-review.md。主agent冻结gateway/entry.py、npc.py、dialogs.py、npc_policy.py、standalone.py、web/npc-ui.js/live-connection.js/world-player.js/index.html供此有限复核。
必读 docs/research/npc-dialog.md、tasks/T018-dialog-state.md、CONTRACTS与当前diff。现服两125Lua目录清单与研究副本一致（evidence/t014-npc-deployment.json）；281 choice1只读，后续扣款传送不开放；295choice1纯文；283旧057→111免费传送保留为策略choice2。没有新实服NPC验收，不操作账号/控制台/缓存。
重点查：共用request_lock与资产/移动互斥、请求去重、原选项ID和revision、NPC身份/可见/距离/移动截止时钟、关闭不发游戏包且旧关闭不清新窗口、迟到A7不激活新菜单、超时或发送await换epoch不伤新会话、不明结果不重发、legacy teleporter保持语义、UI旧HTTP/phase隔离、F3不误归因。
允许离线Python/Node测试；不要Chrome/实服/原控制台。已有test_npc_session.py10项、test_npc.py19、test_dialogs.py17与offlineChrome test_npc_ui.py。不要只复述测试，用独立触发序列验证实质风险。严重问题及时消息。报告具体行/触发/修复建议和验证边界；有限复核完成即交付，无需提交，不改代码或总状态。
