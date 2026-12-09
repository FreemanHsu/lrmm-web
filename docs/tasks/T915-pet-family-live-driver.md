# T915 · 共享单次宠目标技能实服驱动扩展（只编写，不执行）

共同基线为本任务root提交。T913核心/T914界面按CONTRACTS顶部并行；root随后集成，不能读其未提交实现作为依赖。必读T912–914、research/t908、tests/browser/test_pet_target_live.py及其unit、live_owned_session.py、T899实际report有限状态/原包验证脚本。复用已有正常登录/移动/召唤/预览取消/单次施放/收回/恢复/重登能力，不复制一个新登录驱动。

允许只现tests/browser/test_pet_target_live.py、tests/unit/test_pet_target_live_driver.py及必要新tests/unit/test_pet_family_live_driver.py、本task。无外部执行权：绝不运行--execute或连接本地网关/SSH/Chrome/API/SQL/游戏/配置凭据，不改产品/公共文档/缓存/原资料。仅离线纯辅助函数测试，import无副作用。

新增显式固定profile选择，初次root先21：341Lv38/variant1/历史口袋3/21lv3/16MP；15：327Lv38/variant1/口袋4/15lv3/16MP；20旧fixture helper兼容，当前历史口袋1/208Lv16是T899收回后，不可沿旧6作为新的实际事实。CLI每次只选一profile，一次98；fresh完整记录、MP、人物1707120702Lv15与六宠/空装备/和平状态要核。口袋选择必须匹配整个预定身份，不能自动借不同宠物。新003保存起点已支持，有限权威静止恢复复用；绝不能靠浏览器动画写坐标。

所有proof/expected/相邻MP/99与9A技能等级/宠记录variant与槽核对参数化，不盲目替换20常数或把21包当20。成功/失败/抵挡按实际一次结果记录，不重试随机成功。15可记录45技能15结束但不得以必须出现结束使整个结果误判；不等怪45开始。21后怪死亡/实际HP变化从服务器记录，不能施放后还要求目标活着；普通战斗/拾取不能混入。完整非目标资产/六宠仅选中槽及HPMP合理变化分离，结果不明则保存证据/恢复/关闭，不重复经济命令。

采用严格新var前缀及明确--execute/网关PID，真实当前root租约另记；原T899报告不改。实际执行期所有HTTP和raw有效证明、sourcehash稳定、正常下线、仅64/69恢复零重发仍要求。交付commit、离线helper回归、未验边界及独有var后停止。root审查后唯一实际运行；不要把离线样本称施放成功。

## 已交付实现与离线检查 · 2026-12-09

本树基线e33196c7c8e8ef4c4a6e60e159f59ed04b009481。仅修改既有driver、旧unit、一份新family unit及本task；不依赖T913/T914未提交实现，不改产品。根集成前须保留与冻结profile的capability逐字段一致检查。

- CLI必须且只能给一次`--profile`，精确取`own-pet21-level3-v1`、`own-pet15-level3-v1`或`own-pet20-level2-v1`，输出必须为所选技能对应`var/t915-pet21-actualNN`、`var/t915-pet15-actualNN`、`var/t915-pet20-actualNN`的新目录；继续要求显式执行开关及正gateway PID，租约由root另记。根首轮仍按21。新20固定候选口袋1，旧helper无profile参数仅为T899口袋6历史兼容，不是新的执行默认。
- 固定角色Lv15/完整六宠/空装备/静止和平门禁沿旧流程，按口袋+resource/currentLv/variant/MP及完整120字节origin/hash复核，禁止搜索借用别宠。保留完整source作为召唤意图；召唤/收回实际转换包和完整后续BC/67证据均参数化，收回67额外核variant。
- 99按当前skill/caster/target归属（99不含等级）；9A独立核skill/level/owner/slot；每次仅一次HTTP及同epoch唯一98。相邻MP按10或16核，保留自然回复；失败/拒绝却出现下降、重复扣减、矛盾99一律不能冒称确认。
- 15的skill15/effect4结束仅可选证据，既不等怪45开始也不等结束才判结果；与主人4/群11隔离。21记录同代权威目标HP/死亡及移除/换代未知，不要求施放后仍活着，不解99尾或推导伤害。无普通战斗/拾取动作。
- 六宠和全部非目标资产继续严格核，选中宠只放开实际槽位转换与主人/该宠HPMP，并核生命属性合法范围；额外保留非目标完整raw以及选中宠沿既有recall契约的稳定raw身份片段。若实际击杀带来其它资产/经验变化，仍保留差异交root审核，不静默放宽资产规则。
- 未决或施放写入/证据异常时保存证据并最多一次正常权威恢复，要求新entry仅64/69；不以恢复补旧ACK，不重施放。若已经尝试收回或恢复，错误收尾不再次发经济命令/猜槽位，沿正常关闭并留root审查。旧登录、移动、正常UI及关闭全部复用OwnedSession等共享工具。

最终执行的离线专项：`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_target_live_driver test_pet_family_live_driver -v`，22项通过（旧8+新14）；`git diff --check`通过。新专项包括静态归档T899 actual02真实report/raw的旧20失败与收回/恢复离线重核，原归档未修改。旧unit仅补齐合成HP变更的对应`hp`字段，使其与同一fixture的stats一致；未改既有结果期望。

未验：新15/21正常Chrome/生产接线/实服及随机结果、真实MP消费、15真实结束、21真实伤害/死亡、恢复切点/保存/Windows；须由root集成后有限执行，离线通过不是施放成功。本任务没有执行driver、Chrome、API、网关/游戏/SQL/SSH/配置凭据操作。**无独有var、无缓存或外部产物**；提交交付后停止，等待root验收与里程碑清理。
