# T1087/T1088 · 宠18对另一自有活动宠的公共合同

root冻结于124b077b之后；依赖T1085的原证和已集成T1077/T1078自身策略。当前self首次763已取得真实99(0)失败样本，召回工具时界问题正在接续，不刷成功。此合同仅新增另一只自己的活动宠目标，不能用self/owner样本代替。无第二账号、无新地图、无复活或成长前置。

## 文件归属与协作

- T1087模型/session：gateway/pet_positive_skill.py、gateway/pet_positive_session.py，相关新unit与必需旧unit夹具/兼容断言，独占var/t1087；不改client/standalone/web/公共文档。
- T1088正常UI：web/pet-positive-ui.js、web/index.html，相关新JS测试和必需旧测试夹具，独占var/t1088；不改gateway/world-player/quickbar公共策略。
- root：gateway/client.py固定sender、共享接线、CONTRACTS/FEATURES/CURRENT、scripts/test.sh、集成验收。子任务不实服、不HTTP/SQL/Chrome、不共享缓存、不修改其它工作树。独立codex分支，基线为本合同提交；交付有限commit/日志后停止。

## 公开接口与纯模型

仍POST /api/skill/pet-positive五顶层字段epoch/request_id/caster/target/expected。owner三字段、self四字段及既有语义保持。另一宠target严格六字段：`{kind,id,entry_generation,generation,resource,level}`。kind为另一当前active槽0..2且不等于caster.slot；id仍当前主人entity0..1023；generation/resource/level来自该目标宠，entry_generation为当前入图代。数字排bool、未知字段拒绝。目标宠不必具备18 profile。

`other_profile(caster)`固定已审278/Lv35→18lv3/16MP/8格/5000ms/effect5，profile_id=`own-pet18-level3-other-pet-v1`，target=`other_pet`。`PetPositiveOtherCast`复用宠目标双证/无45策略，kind=`pet_positive_other`，effect_observed始终false。匹配99必须caster_slot/skill18/target_slot/ownerid全符；收据冻结完整两方身份。99(1)+相邻16MP仅result_observed，0无MP为failed、2/4/6/9无MP为rejected、14+16MP为resisted，其它/缺证/矛盾为unconfirmed。自然回复、原45严格水位、无重发沿既有模型；主人MP/目标MP/45不能补施法宠消费。不得泛化owner原三证confirmed。

`pet_positive_other_request(caster_slot,target_slot,owner_id,identity)`只编码固定18、互异0..2槽、owner<=1023、私有5B。root提供`GameClient.send_pet_positive_other(entity_id,slot,target_slot,*,guard=None,on_write_started=None)`，内部沿现私有guarded sender/连接锁，不接HTTP身份尾；session应调用此精确签名。

能力在原casters/self_casters之外新增`other_pet_casters`，每行为`{caster,profile,cooldown_until,targets:[六字段target]}`。targets仅当前完整、活着、state0的另一只自有active宠，按slot升序；空目标可不列caster。严格缺该能力不能由UI遍历roster推授权。旧消费者可接缺第三数组的旧快照，不能借其它数组开启other模式。

## 选择、写锁和连续性

沿现online/ready/完整资产/client/zone/world/entry/全部共享锁/空闲约束。主人、caster、target实际静止且位置权威；caster完整stat、alive/state0、16MP、已审provider；target完整stat、alive/state0、resource/level/generation精确。距离为caster.cell→target.cell的Chebyshev<=8，不能拿owner距离替代。目标无MP消费门。读取preview冻结完整两方identity/position、caster MP/profile，写锁内再次检查；未派发身份变化拒绝0write。

pending逐当前包保护双方身份/generation/lifecycle；任一被召回、替换、死亡、运动失效、连接代次变化或原战斗污染即不明并沿现一次恢复。两宠generation数值不必互异，身份以槽+代际等完整字段共同确定。自然目标MP变化不能完成/破坏施法消费归属。已冻结终态不能被晚包翻写。仍共享同caster CD/业务锁/request_id，与owner/self/其它宠技能互斥，不按target造新CD。

## 正常玩家入口

现I技能面板target控件增加value=`other_pet`、文字“另一只自己的出战宠”，另`pet-positive-other-target`选择具体目标槽/名字/等级，仅该模式显示。候选来自明确能力并交叉核当前投影。目标/施法宠/任何相关代际或位置变动使未发预览失效；确认唯一原端点；pending/unconfirmed全模式锁；取消零POST。

不把目标永久身份存入快捷栏：沿当前快捷激活仅进入正常预览、使用当前面板目标模式；刷新初始owner策略保持，历史other收据只显示事实、不重发。迟HTTP/旧stream/旧entry隔离保持。result_observed明确仅本次回复与消费，目标宠当前效果未知；不造效果计时/图标/收益/主人动画。world-player原owner展示白名单只kind=pet_positive且target.kind3，root核其保持。

## 验证与完成标准

T1087需实际pure与真实session/sender fake边界测试：互异槽编码、完整六字段/两宠代际、目标8/9格与owner距离无关、目标死亡/召回/替换、queued guard撤销0write、各MP归属、两证双序/0/14/缺证/矛盾、共享CD/跨目标request_id、原owner/self兼容。不写镜像实现测试，不伪装实服。

T1088需既有normal UI组件离线测试：明确第三能力、两宠选择、预览冻结与变动取消、一次POST、pending/历史/迟HTTP/旧stream、窄屏布局相关结构；不自行开本机网关或将合成当实服。

root顺序审查、sender接线、正常页面显示和新实服再验收。实际只一次另一宠请求，真实结果保留不刷成功；两次召唤/召回可影响协同与属性，必须重放每笔原BC/BD及全资产，不能预设纯槽位移动。活动HPMP跨entry回退、效果覆盖/自然结束/收益/Windows/全保存仍欠。子交付仅待验收，不以测试数替代可玩结果。
