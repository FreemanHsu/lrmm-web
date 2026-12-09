# T1016 · 宠18本人纯模型原语

基线 `e09c871d3cacfe6b43c33dffaf3f8dcb1a3c0212`；分支 `codex/t1016-pet-positive-primitives`。仅新增独立纯模型、窄测试、本任务及 `var/t1016/` 证据。交付待root主验；没有修改旧公共代码、共享缓存或配置，没有实服/API/SQL/网络/浏览器/凭据读取、服务进程操作。

## 固定接口

沿 [T1015](T1015-pet-positive-integration.md) 和 [T923](../research/t923-positive-pet-contract.md)：

- `profile(caster)`：只接受精确 `{slot,generation,resource,level}`，slot0..2、generation1..JS_SAFE、resource278、当前level35。返回新字典 `{profile_id:'own-pet18-level3-self-v1',skill:18,level:3,resource:278,pet_level:35,pet_generation,mp_cost:16,max_distance:8,cooldown_ms:5000,effect:5,target:'owner'}`；非法或其它资源/等级返回None。
- `caster_variant(caster)`：合法候选仅返回0，历史variant1不授予资格。profile不证明出战/存活/当前配置/权限。
- `pet_positive_request(slot,owner_id,identity)`：11B固定 `98,slot,18,3,owner_id:u16LE,identity:5B`；slot0..2、owner0..1023、identity严格bytes且长度5，无默认身份或任意skill/level/kind入口。原包没有level字段。私有身份仅由host当前已鉴权连接传入；错误不含传入值，public不持有身份。全部测试身份都是明确synthetic。
- `PetPositiveCast(request_id,caster,target,before_mp,max_mp,barrier)`：target严格 `{kind:3,id:0..1023,entry_generation:1..JS_SAFE}`；beforeMP≥16、maxMP≥beforeMP、均u16，barrier0..JS_SAFE。`observe_stats(slot,values,seq)`、`observe_alarm(parsed99,seq)`、`observe_effect(parsed45,seq)`、`finish()`、`public()`。

public严格为 `{kind:'pet_positive',request_id,skill:18,level:3,caster,target,expected:{mp:before_mp,cost:16,effect:5},status,mp_observed,result_observed,effect_observed,raw_result}`；raw_result初始None，其后只保留首个匹配u8码。输入及public嵌套对象均独立副本。没有epoch、时间、maxMP、持续时间、身份或当前效果表字段。

host添加epoch/started_ms/cooldown_until/prior_session；沿25教训started_ms固定预约时刻，真实write_started_ms另记用于write屏障/CD。纯模型无时钟、计时器、传输、资产写入或重试。

## 证据及终态边界

三证确认：当前caster的相邻stat11恰好下降16 + matching99(1) + 同owner/kind3/action0的45按消息内顺序最终effect5=18。六种到达顺序均接受。每个通道共用严格递增RX水位，合法不相关事件也推进水位；旧/重复序号不补证。fresh畸形在任何水位/事实变化之前报错，bool/NaN/额外字段均拒绝。terminal所有事实封存，晚来的有效或畸形事件不能翻写。

自然MP增长更新相邻基线；同值不是扣费。不从前像净差推扣费。未知下降、第二次下降（含第二次16）、stat13改变、MP超maxMP均立刻unconfirmed；同包maxMP改变不会先记录扣费。owner及其它宠的stat11/13既不补证，也不改变caster基线。host必须先确认当前BC/BD已被权威应用，并在换代/换图/退出/断线/污染时finish；新66、旧历史45、ownerMP及9A不补旧三证。

|本次已观察事实|结果|
|---|---|
|99=1 + 单次相邻16MP + 主人开始45齐|confirmed，仅证明本次开始曾观察|
|99=0，无MP/开始45|failed，不自动重试|
|99=2/4/6/9，无MP/开始45|rejected|
|99=14 + MP，无开始45|resisted，无成功效果承诺|
|0/拒绝与此前MP或开始45矛盾；14与开始45矛盾|unconfirmed，沿旧pet_target统一未决状态|
|不同匹配99码、同owner的effect5最终被其它skill开始占用|unconfirmed，保留首个99/已到历史事实|
|未知99（包括3/5）、缺证finish、上述MP归属丢失|unconfirmed|

已终结的failed/rejected/resisted等不会因未来事件回滚；这与T1015终态锁定一致，矛盾判断发生在pending期间。未知合法45 action只推进水位、不作为开始；host既有权威reducer对未知当前owner action仍保持拒绝规则。一个45中的重复effect5取最后一行：7→18可记开始，18→7为未决。其它effect槽不能替代5。

45结束不删历史effect_observed。窄测试将真实纯owner reducer与意图组合：18开始→99(1)→携带skill7/effect5的结束→迟MP，receipt可以confirmed，而当前owner效果保持已结束。纯类本就没有当前效果状态，不重挂、不推算6000ms；当前展示只能读world.skill_effects。完整覆盖/收益/自宠目标等仍不在范围内。

## 来源与有限验证

已读CURRENT/CONTRACTS当前宠目标与主人effect合同、T1015、T923、T908及引用归档，复用pet_target_skill、owner_cleanse_intent/codec、skill_effects的接口边界。T908关于variant1的旧建议按T917/T923更正为0，不重研公式或重新读取原可执行文件。原18 Data offset1472/16B及Property offset768/44B、race5与窗口hash记录于 `var/t1016/source-hashes.json`；其来源是已归档原证，不代表当前运行许可。

检查记录：

- `python3 -B tests/unit/test_pet_positive_skill.py -v`：24项通过，含三槽×六排列、全部256结果码与MP/45矛盾、相邻/双扣费/maxMP、strict形状和水位、terminal隔离、原parser、晚确认/效果结束组合。见 `var/t1016/unit-initial.log`。
- `python3 -B -m unittest discover -s tests/unit -p test_skill_effects.py -v`：17项通过，见 `var/t1016/related-pure.log`。
- `python3 -B docs/evidence/t923-positive-pet-contract/probe.py`：归档PASS，8引用、15窗口、2配置、14历史宠及合成协议/owner归约检查；没有`--sources`或实服。见 `var/t1016/archive-check.log`。
- 初次日志目录创建因工作树在默认写沙箱外被拒，测试未启动；按root明确允许独占树写入提权后执行成功。原失败保留 `var/t1016/setup-failure.log`，不是测试失败。无功能测试失败被覆盖。

没有重复默认全套、会话或浏览器测试；公共接线尚未由此提交实现。新源、基线依赖和归档引用的SHA及检查命令/退出码一并版本化；没有任务所需的独有未归档输出。

## 接入与未完成范围

root继续sender/session/UI/当前配置与真实成长前件。host必须独占一笔手动意图、当前owner与caster代际/状态、写guard和统一RX屏障、当前完整effect5空槽前像、共享业务锁/宠代际CD、距离/静止/生命及自动战斗排除。发送后的本次45不能再用“effect5必须空”作continuity门；其它来源占槽/归属丢失应finish。

本提交不证明当前配置、召唤/复活资格、18真实消费或成功、收益/持续长度/覆盖、原表现、Windows或HP/MP持久化。root另行核定的数据库结果不冒充本任务验证。完成离线交付后停止，等待主验。
