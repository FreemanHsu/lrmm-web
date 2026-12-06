# T072 · 被动金币权威状态
基线715e079（T066源研究/T071纯codec已提交主验）。只读投影，不启用买卖。必读CURRENT/CONTRACTS/research/basic-shop.md、gateway/shop.py、entry.py/standalone.py、技能非online缓冲冻结测试。独占gateway/entry.py、gateway/standalone.py、tests/unit/test_gold_state.py、本任务单；不改其他文件。world.player.gold用66 record20:24 u32；BE严格5B绝对值先解析后修改，emit('gold',gold=...,received_ms=t)，绝不本地加减或推断交易成功。非online阶段后旧缓冲BE不得修改/恢复有效性；新66重新建立接收上下文。首次入图66之后ready之前合法BE可更新。旧client已有闭包隔离，测试明确验证；不把skill_change_resync命名借作金币通用状态，用专属flag/上下文。没有world时只发必要元数据或忽略，勿创建假角色；畸形BE不半更新。测试覆盖高位/0/同值、既有historical66偏移、非online和新66、合法BE入图期、未知/断线，余额不充当ACK、不发9B/9D。无联网/SQL/缓存/共享服务权限。完整默认回归由root整合后执行。交付待主验不提交。

## 2026-12-07 有限交付 · 待主验

仅修改本任务归属的 `gateway/entry.py`、`gateway/standalone.py`、`tests/unit/test_gold_state.py` 与本任务单；未提交。没有网络、SQL、登录、缓存/旧项目修改，也未触及主流程的视觉文件。

- `66` 从106B角色record的 `[20:24]`（正文 `[27:31]`）读取u32，新增 `world.player.gold`。历史fixture值4172224935保留无符号含义；不当作当前余额。
- `BE` 复用 `shop.gold_update` 严格5B解析；先完整验证，再替换绝对余额。66与合法BE发布 `gold` 事件，含 `gold/received_ms`，基础emit提供epoch/id。畸形BE不改world、seen、接收序号、上下文或事件。
- 独立私有 `gold_context=(epoch, client, world)`；非online立即清空，随后online阶段通知不会恢复它，仅新66建立新上下文。首次66之后、ready之前可接收合法BE；没有world或上下文失配时忽略，不创建角色、不恢复旧有效性。
- 未增加9B/9D入口、请求、交易确认或本地金币加减。BE只更新金币，不调用背包/技能操作观察器。
- 两轮离线retry复现发现既有packet闭包晚绑定：第一轮callback在第二轮client建立后会误判当前client并处理旧BE/66。仅以每轮独立owner默认参数绑定修复，保留复现测试；修复前该测试FAIL，修复后PASS。没有重构其它生命周期。

验证：

`PYTHONPATH=tests/unit python3 -B -m unittest test_gold_state test_entry test_shop test_skill_session test_equipment_session test_standalone test_selfheal_session`

86项PASS，含新增金币10项：historical66及邻接偏移/u32高位、零和同值、入图期间BE、online被动更新不归因ACK、畸形拒绝不半更新、所有非online阶段锁存、新66重建、断线/无world、map转场、epoch/client/world身份变化、旧client直接替换及同run_session两轮retry回调隔离。`git diff --check` PASS。

完整默认回归由root整合执行；未做浏览器、实服金币/目录或任何购买验证。本任务仅被动金币权威投影，待主验收。

主复验：阅读66/BE与gold_context/两轮packet owner修复，独立10项PASS；已接入当前epoch/stream金币UI并通过Node与Chrome离线，实际金币仅待下一独立入图观察。
