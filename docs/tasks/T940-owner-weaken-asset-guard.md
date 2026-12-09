# T940 · 真实学习/回城/分配/施放的有限资产核对复用

共同基线root建树HEAD。目标为T937真实流程提供纯资产核对函数，复用现test_pet_target_live.active_assets/origin_bytes及既有timers/vitals边界，不伪装PET19模式、不拷贝完整driver。root独占实际浏览器/API/SQL/网关/角色；你只离线。

必读CURRENT、T937任务、tests/browser/live_owned_session.py、test_pet_target_live.py中的active_assets/check_active_assets与PET19_ROSTER/EXISTING_TIMERS（最新T930时效修复）、test_return_scroll_live.py、T928 actual02必要539原快照。实际arlen1707历史539：Lv200、8宠，活动0=543/3×3709、活动1/2=2035/2034；口袋5=1318；bag槽1普通8593×96；GP4169224835、SP90、9未学。全部是历史，初态fresh不可用这些数值冒充权限。

限定目标：新tests/browser/owner_weaken_assets.py（纯函数，无import动作/IO网络）及对应tests/unit/test_owner_weaken_assets.py、自身task。接口与root先沟通，建议check(initial,previous,current,*,returned=False,learned=False,allocated=False,cast=False)→冻结/不改输入的结构化report；返回严格经济差异与需根核的vitals/timers，未知保护字段差异抛错或显式not_safe不可继续。expected仅允许：returned使初普通8593槽1减1；learned使GP减70000和唯一9lv0/SP0；allocated要求learned、SP减5/9lv1 allocated5；cast只是允许主人MP权威变化归类，不改物品/GP/SP。每阶段布尔只由root匹配真实收据后设置，函数本身不是ACK证明。

初态严格fresh完整8宠及原记录、3活动/5口袋对应PET19_ROSTER、当前普通8593足额、无9、四项任一满级前置；主人活状态与全部资产可核。地图/坐标可变化但必须已有支持地图且完整新入图，测试不得用省略完整性绕过。其余经济/技能/任务/物品/宠记录/布局/成长字段保持精确。沿已有极窄当前543三3709跨entry原67匹配时钟及EXISTING_TIMERS，有限elapsed与非增约束不得放宽；尤其不能恢复至初值绕过previous。活动HPMP/经验变化完整保留差异和分类，不凭MP自然恢复假设遮掉下降；已知跨entry回退标requires_root_review，不补ACK、不自改存档。口袋全raw维持严格。若现差异源可用现helper引用即复用，不另造游戏数据。

测试重点合法阶段的精确数量/金币/SP/技能变化、假阶段/缺前件/重复消费/新槽或未知字段/原始身份漂移拒绝、装备时钟增加/超时/无fresh原67拒绝、活宠vitals保留非经济观察而不是写回。必要历史源哈希引证，合成交易测试明确标synthetic。禁止SQL/API/游戏/Chrome/网络/进程/cache/主库写。按工具写自己的隔离树，完成提交+测试+证据/var清单后停止。

## 离线交付

仅新增 `tests/browser/owner_weaken_assets.py` 与 `tests/unit/test_owner_weaken_assets.py`，更新本任务。纯接口：

`check(initial, previous, current, *, returned=False, learned=False, allocated=False, cast=False, observation_limit_seconds=600)`。

四个布尔从调用方当次fresh初态累计；必须由root核实际原收据后置位。返回独立JSON-shaped dict，不改输入。`safe=False`或非空`requires_root_review`都停止后续业务，由root核证；结构、前置、时效错误抛AssertionError，保护资产差异保留在`protected_differences`。函数没有ACK、重试、存档或实服权限证明。调用方把gateway/tests/browser放入Python路径；直接复用`active_assets`、`origin_bytes`、`PET19_ROSTER`、`EXISTING_TIMERS`与`ordinary_return_scroll`，不构造PET19执行profile、不调用其driver。

返回初态/当前及previous/当前差异、完整宠origin差异、累计阶段、观察窗口、物品/宠装备时效、生命魔力与经验观察。当前地图仅003/057/111/112/113/114，要求当前完整快照、活动碰撞地图epoch及八宠完整raw；不把collision.complete（动态NPC覆盖标记）误作新入图条件。技能按编号归一顺序后保留所有记录字段；新增/变化未知资产字段拒绝。普通8593源槽1只可减一（最后一张时删除），9学习精确70000GP/0SP、分配精确5SP/一级/allocated_sp5；假flag、重复消费或previous已领先于flag皆拒绝。

活动543三3709只沿现跨entry新67和有限秒级时效边界分类；每次都用previous非增校验，包括当前回到initial值的情况，原始时效与三槽数组必须完整对应。owner/活宠HPMP变化保留，无“MP自然回复所以可忽略下降”推断；跨entry与下降均待root核，经验/成长仍是保护差异。原始身份/成长/非HPMP属性/装备身份保持精确；口袋全raw保持精确。active原92..99时效沿既有边界，完整origin差异仍返回，不新增存档解释。

证据仅使用已有历史539：`docs/evidence/t928-pet19-actual02/report.json`，SHA256 `7f77971416534bbb0c4882766236316033b2a9259315b3b18848c5cb95660497`，`relogged`快照。测试锁hash；所有回城/学习/分配/施放/时效变化显式synthetic，不是fresh权限或实际结果。第一轮发现bridge_ms真实为带小数数值，已改为有限int/float及单调窗口，未弱化计时范围。

验证：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest -q test_owner_weaken_assets`，8项通过；覆盖合法阶段与不改输入、假flag/前置/重复消费、最后一张普通8593、新槽/未知字段/raw身份与成长漂移、完整入图/宠快照、时效增加/归初/超时/缺新67/短数组、vitals保留与经验保护。`git diff --check`通过。未执行游戏/SQL/API/Chrome/网络/网关/共享cache/凭据读取；无独有var、无需要归档的临时产物。提交后停止，实际运行与恢复/所选保存由root独占。
