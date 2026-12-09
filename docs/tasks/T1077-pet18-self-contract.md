# T1077/T1078 · 宠18对施法宠自身

共同基线为本合同提交（父cc08e3c5）。root负责公共接口、client发送、standalone/provider、index.html、world-player、集成与验收；T1077负责纯模型/session与其有限Python测试；T1078负责既有pet-positive-ui.js及独占JS/浏览器测试。各自独立codex工作树，不改共享缓存、不登录/HTTP/SSH/SQL/进程、不操作角色。原研究目录只读。必须先读CURRENT、CONTRACTS有效T1015/T923接口、FEATURES及T1076、t908/t923研究、当前pet_positive和相关测试；历史前件不可冒充fresh。

新增玩家操作：正常I技能面板选择已审278/Lv35出战宠，选择“施法宠自己”，预览/取消/确认一次18lv3。仅关系0，同一caster槽/代际；不扩另一宠/别人/任意等级，不重演已验主人目标。原18 mask允许自己；宠目标kind为出战槽0..2，id为当前主人entity，尾5B只由当前已鉴权连接私有提供。原宠目标没有主人45开始三证，不能伪造效果或降低原主人门槛。

## 冻结接口

- 复用POST `/api/skill/pet-positive`、五个现有顶层字段、现有共享锁/请求ID/CD/生命周期/恢复通道。
- owner目标与profile、收据所有既有字段/含义保持。self目标严格为 `{kind:caster.slot,id:当前主人entity,entry_generation:当前entry,generation:caster.generation}`；数值排bool，kind只能等于本caster槽，资源/等级仍278/35，身份/代际/完整当前BC/BD/生命/静止/非普通战斗在写锁内重核。
- 新纯 `self_profile(caster)`：沿原profile所有常量，仅profile_id=`own-pet18-level3-self-pet-v1`、target=`self_pet`。当前配置授权复用已核原18完整provider与mask，不能仅凭静态profile放行。
- 能力投影扩为 `{casters:[原owner行], self_casters:[同形行但self_profile]}`。UI兼容旧仅casters的快照，缺self_casters就不开放self；新的session输出两个明确数组，不把主人效果槽占用作为自己目标的效果占用事实。
- 新固定codec `pet_positive_self_request(slot,owner_id,identity)`：98/slot/18/slot/u16(owner_id)/identity5。无任意kind参数。root接 `GameClient.send_pet_positive_self(entity_id,slot,*,guard,on_write_started)`，复用当前私有guarded sender；T1077 session在self分支仅调用此接口，owner仍原send_pet_positive。
- 新纯意图 `PetPositiveSelfCast` 接受现有构造形状，但严格self目标。统一递增水位与原MP相邻扣16、matching99原规则。public `kind=pet_positive_self`；其它同形收据字段保持，effect_observed始终false。99(1)+相邻扣费16→终态 `result_observed`，含义仅“收到此次成功回复与MP消耗”，不称当前效果开始/保持/收益/自然结束或保存。原owner继续唯一 `confirmed` 三证。
- 0且无MP→failed；2/4/6/9且无MP→rejected；14+MP→resisted；未知码/缺证/矛盾/二次不明扣费/换代/旧连接/超时→unconfirmed，既有一次恢复与不重发策略。失败/拒绝/抵挡不假定效果。45不能补self成功或修改效果；若消费此通道，仅严格校验/推进水位，不借主人状态证明宠效果。原已完成receipt不可翻写。
- 当前self效果状态明确未知，不用主人66效果表替代，不造6秒倒计时/状态图标/增益；原owner显示及音画白名单保持。新self终态不进入owner动画。首次可只显示真实结果和MP文字。
- 目标切换会取消旧预览；pending/uncertain锁住操作。预览完整冻结target含generation、caster、MP/位置/profile；旧流/旧epoch/迟HTTP/刷新/历史不再发，取消零POST。owner与self请求ID不能交叉复用，同宠CD共享，target不是可任选的kind。

## 归属和验收

T1077只改 gateway/pet_positive_skill.py、gateway/pet_positive_session.py、相应tests/unit和本任务交付说明；T1078只改web/pet-positive-ui.js、独占相关tests/js及必要独占tests/browser文件和交付说明。root增加HTML目标select `pet-positive-target`，值owner/self_pet；T1078需对旧测试缺此控件兼容owner默认并在交付指出新控件。root处理公共client/standalone及原表现隔离。任何必要接口变化先给root具体证据，不能悄然扩范围。

测试必须证明owner三证不退化、self正确kind/身份尾（仅合成身份）、错caster/代际/其它宠拒绝、仅MP或99不完成、99/MP两种顺序、自然MP回复/重复扣费/旧事件、未知/0/14、owner45不补证、召回/换代/断线/共享锁/CD/重复请求；UI证明正常选择/取消/确认、完整收据语义、旧流/历史/刷新不重放，且owner旧路径仍过。不机械重跑全仓库，不声称离线等于实服。

实服由root稍后独占选择自有1707120702，新fresh核其278完整前像；历史704/705已完成复活和成长，不重复复活/升级或主人目标施法。一次正常召唤→self18单次结果（不刷随机成功）→必要正常召回/恢复/资产核对。活动HPMP跨entry债务、self状态收益/自然结束/原视听/Windows均继续留队列。当前arlen八宠没有已审278，不可混用角色或profile。

交付必须commit、clean、实际测试日志和源码/产物指纹；只进入待root验收，完成后停止短期任务。无默认实服权限，不创建永久自治目标。

root补充：self目标距离为caster→自己0，不套主人与宠8格；原owner分支不改。双方真实静止/代际前件仍保留。
