# T1111 · C7纯模型和C7编码

状态：待实现。共同基线为包含本文件的T1110公共合同提交。独立树 `/Users/jun/.codex/worktrees/t1111/lrmm-web`，分支 `codex/t1111-bulk-revive-intent`。执行者 `t1067_slot0_recall_preparation`，沿用已指定gpt-6-astra/high。

先查实际适用AGENTS；必读完整[T1110公共合同](T1110-bulk-revive-shared-contract.md)、CURRENT、CONTRACTS有效索引、FEATURES D09/D10、HANDOFF授权相关及evidence/t1108-bulk-pet-revive和t1109-bulk-budget-review全部说明。再读现有相邻代码/测试，不重复原证研究或全域数学。

仅拥有：gateway/pet_revive.py（仅新增codec及澄清C7不校验tax的注释）、gateway/pet_revive_all_intent.py、tests/unit/test_pet_revive_all_intent.py、本task交付段与独占var/t1111。不得改公共Standalone/MRO、HTML/world-player、其它已有UI、CURRENT/FEATURES/CONTRACTS、价格provider、公共缓存。接口严格以T1110为准；发现不一致先发root具体证据，不能默改公共接口。其它子模块未到时可用测试内局部替身，不能把替身或临时模块当产品交付；root稍后整链验证。

无任何实服、游戏HTTP、浏览器、SQL、服务/进程操作权；不读或输出凭据，不运行原机器码，不清理其它树，不推送。现有角色前像只为历史，不可作为操作依据。

完成标准：实现合同规定的有限功能及实质异常/代次/部分结果测试，现有相关行为保持；保留原失败、修复原因和复现命令，输出文件SHA与明确离线范围。只做本范围，提交有限commit后停止待root审，不自集成或扩展新机制。root负责公共接线、正常Chrome、独占实服/恢复及总验收。

## 交付（纯离线，待root集成验收）

在共同基线 `8e6bca4c` 上仅实现本task四个归属文件。`revive_all_request`输出原三字节C7，严格NPC0..63/税0..255真int，并澄清9F校验税、C7不校验；旧单只codec不变。

`PetReviveAllIntent`冻结完整20位置私有前像、所有state1目标及可信quote六字段、服务/epoch/RX floor/金币和最高总费。纯层核报价集合、槽/等级/代次、严格类型、统一非空profile、费用与上界和；当前可信provider域和逐税重算由T1112 adapter负责，本模块不维护第二份价格算法。最高总费必须精确匹配报价之和且余额足额，保留“网页有限准入而非原客户端baseSum规则”的界限。

每个实际BE先留pending_gold，下一实际A4才按槽匹配；相同未配对BE重复不改原证序号，fee0每只仍需新BE。逐包用真实PetLifecycle重放、完整before/after与_last比较；接收序号可有无关包间隙，生命周期revision缺口不可掩盖。允许原BC/BD/B6/B8等非目标自然事件，任何67换代/53/8E/8F/91容器变化冲突。来源/raw/hash不生成新包、不回写资产。

公开收据严格合同固定字段，全部深拷贝。异额A4保留原fee与真实delta，row conflict；无BE的候选A4只填实际a4_sequence，其余观察字段null。重复已确认A4只使global conflict，不覆盖该行原确认事实；倒序首次A4记该新行conflict。wire-valid但原Lifecycle拒绝的重复/非候选/空槽A4，只接受真实before==after作为冲突，不构建假after；adapter若先捕获Lifecycle失败仍沿原未知恢复。非候选A4不新增targets行，故global conflict+partial_observed=true可能没有目标行a4_sequence，已与UI沟通。observed_gold初始化为gold_before；余额增加即时conflict并保留实际pending_gold，不产生负的行debit。

非前缀部分成功保持pending直至期限/断开变unconfirmed；不把缺失行补成功、不造汇总ACK、不重试。所有终态收据冻结，后续真实world仍由既有原归约独立更新。未知52/F3不是本模型的整体拒绝证明；6E仍由原owner身份归属/adapter既有失效路径负责，不从原包猜主人归属。

### 有限验证和原始记录

- `python3 -B -m unittest discover -s tests/unit -p test_pet_revive_all_intent.py -v`：初版14项、增加合法未应用A4/不完整源后16项通过；日志 `var/t1111/model-01.log` / `model-02.log` 原样保留。
- 同命令分别pattern `test_pet_revive_intent.py`（25）、`test_pet_revive.py`（17）、`test_pet_revive_payment_session.py`（31）全部通过；本轮最新共89项。每项日志独立保留，无反复全仓/数学或实服检查。
- 新模型测试用既有固定SHA历史67构造明确离线变体，BE/A4全部为synthetic测试输入；真实PetLifecycle.apply/PetView.revived归约，禁止伪造67再解析，完整origin及非目标资产保留。覆盖双目标、活动BD、fee0独立证据、跳槽、异额/超界/余额增加、单总BE、缺证/重复/倒序、全20前像/严格类型/额外键、退役/不完整源、u32总和、原序号/旧epoch、假before-after、深拷贝和终态冻结。
- 初次默认沙箱写独立树被文件权限拒绝，未改变任何产品文件；之后按同一已授权归属经工具审核写入。原拒绝文字保留 `var/t1111/initial-write-denial.txt`，不是测试或产品失败。未有失败测试被覆盖为成功日志。
- `git diff --check`通过；交付SHA在 `var/t1111/sha256.json`，包括代码/task和所有独占日志；无秘密、配置、共享缓存或他树写入。

不表示当前部署加载新C7、不表示实际费用/复活/保存已验。root负责公共接线、T1112整链、正常页面及唯一未来实服验收。本任务提交后停止待审。
