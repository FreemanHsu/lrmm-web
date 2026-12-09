# T915 · 共享单次宠目标技能实服驱动扩展（只编写，不执行）

共同基线为本任务root提交。T913核心/T914界面按CONTRACTS顶部并行；root随后集成，不能读其未提交实现作为依赖。必读T912–914、research/t908、tests/browser/test_pet_target_live.py及其unit、live_owned_session.py、T899实际report有限状态/原包验证脚本。复用已有正常登录/移动/召唤/预览取消/单次施放/收回/恢复/重登能力，不复制一个新登录驱动。

允许只现tests/browser/test_pet_target_live.py、tests/unit/test_pet_target_live_driver.py及必要新tests/unit/test_pet_family_live_driver.py、本task。无外部执行权：绝不运行--execute或连接本地网关/SSH/Chrome/API/SQL/游戏/配置凭据，不改产品/公共文档/缓存/原资料。仅离线纯辅助函数测试，import无副作用。

新增显式固定profile选择，初次root先21：341Lv38/variant1/历史口袋3/21lv3/16MP；15：327Lv38/variant1/口袋4/15lv3/16MP；20旧fixture helper兼容，当前历史口袋1/208Lv16是T899收回后，不可沿旧6作为新的实际事实。CLI每次只选一profile，一次98；fresh完整记录、MP、人物1707120702Lv15与六宠/空装备/和平状态要核。口袋选择必须匹配整个预定身份，不能自动借不同宠物。新003保存起点已支持，有限权威静止恢复复用；绝不能靠浏览器动画写坐标。

所有proof/expected/相邻MP/99与9A技能等级/宠记录variant与槽核对参数化，不盲目替换20常数或把21包当20。成功/失败/抵挡按实际一次结果记录，不重试随机成功。15可记录45技能15结束但不得以必须出现结束使整个结果误判；不等怪45开始。21后怪死亡/实际HP变化从服务器记录，不能施放后还要求目标活着；普通战斗/拾取不能混入。完整非目标资产/六宠仅选中槽及HPMP合理变化分离，结果不明则保存证据/恢复/关闭，不重复经济命令。

采用严格新var前缀及明确--execute/网关PID，真实当前root租约另记；原T899报告不改。实际执行期所有HTTP和raw有效证明、sourcehash稳定、正常下线、仅64/69恢复零重发仍要求。交付commit、离线helper回归、未验边界及独有var后停止。root审查后唯一实际运行；不要把离线样本称施放成功。
