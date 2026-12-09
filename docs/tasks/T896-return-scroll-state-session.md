# T896 · 8593纯状态与独立会话适配

共同基线为本任务根提交（派发给精确SHA）。目标实现CONTRACTS顶部T895/T896冻结契约，输入T893原证/T895当前配置与现return_scroll_profiles，输出纯状态+独立session供root接线。

必读README/CURRENT/CONTRACTS顶部、T893研究、T895任务、hero_revival_session/dye_item_session/equipment_enchant_session/standalone经济门禁。必须复用client.send_guarded/request_lock/身份与生命周期，禁止复制登录/传送框架。

只可改新gateway/return_scroll.py、新gateway/return_scroll_session.py、新tests/unit/test_return_scroll.py、新tests/unit/test_return_scroll_session.py、本记录；root拥有已提交profiles/公共standalone/client/API/web/总文档。接口不能私改，必要变化先消息root。独立worktree。禁止网络/API/SQL/Chrome/实服/凭据/配置/共享缓存/其它agent文件。静态原目录只读。

测试使用合成对象与真实生产Connection写guard能力（现有相关fixtures可读），覆盖契约风险，不写实现镜像测试；root另做公共集成与正常浏览器/实服。无配置/缓存非缺陷，不能擅复制。提交精确代码、专项结果/未验证边界、独有var清单后停止待验；子任务完成只待验收。
