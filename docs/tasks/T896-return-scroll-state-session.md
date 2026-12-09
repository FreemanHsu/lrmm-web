# T896 · 8593纯状态与独立会话适配

共同基线为本任务根提交（派发给精确SHA）。目标实现CONTRACTS顶部T895/T896冻结契约，输入T893原证/T895当前配置与现return_scroll_profiles，输出纯状态+独立session供root接线。

必读README/CURRENT/CONTRACTS顶部、T893研究、T895任务、hero_revival_session/dye_item_session/equipment_enchant_session/standalone经济门禁。必须复用client.send_guarded/request_lock/身份与生命周期，禁止复制登录/传送框架。

只可改新gateway/return_scroll.py、新gateway/return_scroll_session.py、新tests/unit/test_return_scroll.py、新tests/unit/test_return_scroll_session.py、本记录；root拥有已提交profiles/公共standalone/client/API/web/总文档。接口不能私改，必要变化先消息root。独立worktree。禁止网络/API/SQL/Chrome/实服/凭据/配置/共享缓存/其它agent文件。静态原目录只读。

测试使用合成对象与真实生产Connection写guard能力（现有相关fixtures可读），覆盖契约风险，不写实现镜像测试；root另做公共集成与正常浏览器/实服。无配置/缓存非缺陷，不能擅复制。提交精确代码、专项结果/未验证边界、独有var清单后停止待验；子任务完成只待验收。

## 2026-12-09 有限实现交付（待root验收）

冻结基线 `1666cc266f989bf4e996696fee59764443b089b2`。仅新增纯 `gateway/return_scroll.py`、独立 `gateway/return_scroll_session.py` 及两份专项测试，未改profiles、公共host/client/API/UI或全局记录。

纯回执区分源85、B0和正常新entry精确后态；count1清槽/99减1均严格全记录，坏类型原子失败，terminal不升级。正常B0→新66/完整68/69即使缺85也仅记 `normal_entry_inventory`，85单证不确认传送；未知结果不退款、不预扣、无自动重发。

会话通过现 `request_lock` 和生产 `client.send_guarded` 唯一写 `84 slot 03`；同步写锁内复核完整源、存活、同client/zone/world/epoch/generation、宠物身份与共享经济/NPC/技能互斥，保留独立pending而不占inventory_intent。共享check_shop_idle即使回调check_return_scroll_idle也只精确豁免当前自身写guard，不自锁。RX floor/write_started隔离排队前包，原zone旧85允许在world=None时取证但不写world；B1不等待旧85，新zone旧包不取证。重复/畸形B0、不明entry、新角色/客户端或真实reconnect均不确认旧操作。超时与写异常仅中止自有当前连接触发已有恢复流程，迟到timer/HTTP不能改新操作或新client。

Host接线约定已发root：init仅Session创建一次；RX序递增后的early observer先接所有包（包含B0/B1），随后transition(opcode)再begin_transition；66投影后entry；host完整69屏障后ready；set_phase前phase；check_return_scroll_idle进入共享门禁，快照与事件读取clone。原请求epoch不随换图改写；fresh恢复仅释放未知资产锁、保留prior_session收据，历史rid不能作为新请求使用。

静态自审修正两个实际host差异：`authoritative_update`只更新latest[0]，player.cell是66旧入图位置，故from.cell冻结当前已确认静止latest[0].cell；`pet_roster_revision`也随自然BC/BD递增，故写guard冻结已投影宠key/generation/resource/storage/slot/variant/装备身份摘要，不冻结HP/MP或投影revision、不要求额外未投影口袋。没有改冻结公开schema。

专项运行（本树PYTHONPATH、主树只借解释器）：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/Users/jun/.codex/worktrees/t896/lrmm-web/gateway:/Users/jun/.codex/worktrees/t896/lrmm-web/tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest test_return_scroll test_return_scroll_session -v
```

最终 **26项通过，0.075秒**（7纯状态、19独立会话）。会话使用生产GameClient/Connection与合成writer，无socket：一次写/同rid并发、预览取消零写、count1/99、B0/85两序与丢85、B1、单证超时、strict包、模式2不冒已证清槽、RX floor、队列中源/死亡/宠身份/各种共享动作变化、自然宠回复允许、挂起drain/取消/迟到旧异常、重连不补ACK、新client不误中止、旧timer不碰新请求均覆盖。首轮25项通过后，仅因上述宠revision自审修正新增一项并复跑此专项；未套全套经济或默认测试。

证据为本任务记录与可复现两测试文件；独有var：**无**，未产生需要另行归档的缓存/原包/运行材料。未调用网络/API/SQL/Chrome/实服、未读取凭据/本机配置、未改共享缓存或操作服务进程。root仍需公共接线回归、正常页与有限实服消费/传送/恢复/保存验收；真实拒绝、跨服85可见性、未决切点、Windows仍未验证，不称可操作已完成。提交后停止待验。
