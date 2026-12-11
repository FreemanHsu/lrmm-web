# T1796 session08经济与退出核验（保存待entry09）

基线f39d3b481b155b5bc93dc30fabdb75d24abd0cce。仅离线读取指定冻结gzip/state与recovery map；没有服务API、浏览器、journal滚动读取、SQL、游戏动作、生产修改或提交。

**第一阶段通过：两件5917各售1375，HP3704和MP3705各补购一件/5000，GP26670456→26663206；最终HP槽19×2、MP槽13×1、叶357槽20×4，正常offline1045/close1038五连接。尚未收到entry09，不能宣称这次退出后保存通过。**

## 原包与资产重放

recovery-map-session08对应压缩件全部逐项核archive SHA与解压SHA，原session08包6122行，epoch1038..1044。1044原66为GP26670456，原68全库存等于potions08；随后精确8条经济响应如下。独立解码器仅用标准库，不导入生产reducer。

| received_ms | raw | 效果 |
| ---: | --- | --- |
|2418926862.82775|`851500`|槽21普通5917×1消失|
|2418926875.20425|`bed7fa9601`|GP26671831，+1375|
|2418936981.90575|`851600`|槽22普通5917×1消失|
|2418936985.021375|`be36009701`|GP26673206，+1375|
|2418951404.531416|`851301780e02000000000000000000`|HP3704槽19数量1→2|
|2418951421.31725|`beaeec9601`|GP26668206，-5000|
|2418961357.424666|`850d01790e01000000000000000000`|MP3705槽13新增1|
|2418961372.744083|`be26d99601`|GP26663206，-5000|

逐条85应用到1044原68后，与prelogout08完整库存一致；金币`26670456+1375+1375-5000-5000=26663206`。两条当前epoch售出收据对应21/22、5917、各1、1375、confirmed及源/金币双观察；当前购买收据是MP3705×1/5000/confirmed双观察。HP购买已不是最新receipt，故以实际85+BE与完整重放核定，**未拿旧历史operation代替本次成功**。

potions08→prelogout08发送计数差：9E×2、9D×2、84×0。捕获是接收侧，未含原始TX9E/9D；次数由冻结累计计数及当前收据旁证，效果由85/BE独立验证。不宣称核过缺失的TX字节。

## 其它库存、角色与六宠

entry08→prelogout08完整inventory比较只有叶357槽20数量3→4净变；装备均空，其余逐槽8字段相同，包含消费后补回的HP2/MP1。两件新5917已经售出，最终槽21/22均不存在。相比potions08，只有两件售出、HP增加1和MP新增1。

角色完整公开字段的变化仅gold、experience与旧入图cell：XP107568→119268，GP22868198→26663206；level22/完整14属性/free_points/外观等无差异。skills、skill_points、quests、synthesis_techniques相同。

1044原六67各121B，去opcode后的120B与prelogout08完整record_hex/SHA逐个相同；其中五只口袋宠与entry08逐字不变。主战208最终口袋1:1为lv23、XP128369、属性`[0,31,19,43,54,5,5,6,18,15,226,64,226,64]`。相对entry08该宠lv22/XP116669/HP211 MP62等改变；全部17个变化字节偏移列在result01，未用宽泛屏蔽比较。

potions08的当前出战208在0:0，是已接收事件的投影，没有顶层record_hex；其origin记录是过去入图来源，**不能当作当前XP或完整最新120B**。该宠当前完整stats与最终口袋stats一致；最终XP取1044原67，不从旧origin猜测。

读取时一次探索性打印尝试对每只宠直接索引record_hex，因出战投影无此字段报`KeyError: 'record_hex'`；这是审计读取假设错误，不是产品/证据失败。最终辅助明确只比较有完整原67的入图/最终口袋，保留这一缺项说明，不用origin替代当前记录。该次探索命令原错误保留在会话工具输出；正式audit01没有断言失败。

## 位置与正常退出

1044最后75=`75696a686a1972bc22`，source105,106、target104,106；prelogout08 owner_motion_eligibility为epoch1044/confirmedtrue/target104,106。player.cell177,85是1044原66的初始坐标，不是末态；不把它判成玩家没到商店。

offline08为epoch1045、phaseoffline、worldnull、ready/connectedfalse、zone_connections0；last_close epoch1038 complete，roles为login/manager/zone/zone/zone，五连接完整。仅此正常结束，不据此宣布重登持久化。

## 复验和指纹

命令：`python3 -B docs/evidence/t1796-session08-economy-save/audit.py > docs/evidence/t1796-session08-economy-save/result01.json 2> docs/evidence/t1796-session08-economy-save/audit01.stderr.log`，exit0，stderr空。辅助复用上一独立审计的纯字节读取函数前缀，未执行其旧审计逻辑；依赖原件SHA列入result01。所有被读归档与输入SHA也在result01。

| 文件 | SHA256 |
| --- | --- |
| audit.py | `f738dc07e1ff119192a9742cc7fc53d05be745952be80ccd38a251f20b689a11` |
| result01.json | `2e8cb7280c156764f6a025d612cc75a33a833a34c1bf2c1d01ec44740ec0e80f` |
| session08-1038-through-1044-packets.ndjson.gz | `3e35c72a40964a71946829922bd3667020a3f53046d80cce523aec2df5f7125c` |
| entry08/state.json | `2bd8d16dba87967f69063742887fcd770c64698a361a35638313c8e37fe79ab8` |
| potions08/state.json | `64b00f9254195aa5c474f85ae47712dd742beb0ff2335d0f31b07a12de7b86ef` |
| prelogout08/state.json | `e57c45535cd4bc42d43033f5b2262574ee20f70c31976ed0ff9454ca06f38cab` |
| offline08/state.json | `4898aa97e8671801d35a2001ef836a841e6e68585e24d76a27663c3b720fe3a4` |

只新增本目录。entry09未交付前保持保存未验，不扩大为完整客户端或长期日常循环通过。
