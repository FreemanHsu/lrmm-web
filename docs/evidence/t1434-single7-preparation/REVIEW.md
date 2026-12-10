# T1434 单7完整资产守卫候选

状态：有限离线候选已冻结，未执行分配、施放、登录、SQL、浏览器或网络。公共产品/测试源码未修改。root与T1435后续验收后方可接入；这里不授权任何现场操作。

## 调用契约

- `SingleSevenAssets(fresh, rows)`：完整当前slot2/057、六口袋、原66/67/68/43/44/4A/46证明；严格7lv0/allocated0与8SP、无当前业务写。`.fresh`为完整重建证明。
- `allocation_proof(before, after, body, rows)`：实际单7/5SP请求、唯一46/47、生产`SkillAllocationIntent.public()`、完整前后资产、唯一send72。返回`{before,after,body,receipt,raw}`。
- 调用者显式`guard.allocation = proof`，随后`guard.observe(after, rows, requests=...)`重证。
- `cast_proof(before, after, body, rows)`：实际单7lv1当前MP请求、唯一send152、相邻原BD MP减10、当前owner成功99及45 effect5开始，生产`SelfEffect.public()`核对。返回相同五键；显式赋`guard.cast`后observe。
- `observe(state, rows, requests=())`：按原包核阶段；45 action1实际结束；重载无新增写；一次新entry恢复。返回`full_assets/allocation/cast/effect_ended/recovered`及原包证据；`persistence_observed=False`。
- root与flow可以各自使用自己的真实dispatch前像或UI前像，分别核其区间；不强制二者bridge时间相等。每份proof的before时钟必须在其实际原包之前。

候选只接收完整原非认证RX记录，截止当前snapshot；唯一46双捕获按既有`logical_rows`明确还原，不通用去重。47、45、99使用生产安全捕获，未定义尾字节不作结果。恢复不由新66/4A补旧ACK。

## 完整资产边界

完整原66重建owner，包括GP、XP、free_points、budget、全部14stats、色彩/装备外观、cell等；原68所有行与duration逐字段完全相等（包括8326/10800）；原43/44与全部旧技能保持。分配只改7与SP；自用只接受10MP单次实际邻接减值及原BD支持的自然HP/MP单调变化、实际45效果变化。不允许BC/85/BE/75或其它经济/宠物/学习包。

六宠同entry完整公开PetView及原120B不变；新entry仍用真实新67重建，跨entry只复用已证`matches_transfer_record`96..99局部差异，其余字节、槽与身份严格。没有活动宠生命回退例外。

恢复先从已确认cast后像重放完整旧entry尾部BD/45，再与新原66逐字段比对（仅新owner实体ID可以不同）；新entry自己的BD随后独立重建。因此“旧尾MP6→新66 MP5→新BD6”仍拒绝，不看最终净值掩盖回退。180秒为本次观察预算，heartbeat仅复用现有严格None规则，业务send枚举完全封闭。完整请求前缀不可回退，新业务body必须与已赋proof一致。

## root仍承担的前件

本helper验证当前完整原包与当前状态，并保护其后资产；不替代root将新fresh与已保存T1422/T1428历史完整前像比较、绑定archive/SHA、当前加载源、角色选择槽2、lease、原认证及独占close。构造器不会把历史872称当前，也不从“有真实新66”推断历史全资产未变。root须在prewrite核真实结束后才允许唯一resync；helper恢复核旧45结束早于新entry，但HTTP调度权限属于root。

`EXTRA`是直接依赖清单；root来源闭包还需合并`counter_learning_assets.EXTRA`与`dye807_assets.EXTRA`及本候选fixture。`source-sha256.json`列出本次离线实际导入的仓库Python源码与明确输入，可用于补齐闭包；不执行这些文件的live main。

## 离线检查与原失败

真实历史输入：T1422 `recovered` epoch872，原report SHA `0cfc4546f1f465da8fc4b58a3cb6eb2c6d854770c744d05ecdf691bfa2253204`，raw SHA `9c4175b83c8ba0f51da1886b9cd1cdf1f30dc0fb3a7571c91ef66427e6fccc6b`。只读重建6原67、68/8326、43/44、完整owner/技能/双46。

`test_single7_assets.py`的allocation/cast/end/recovery均明确synthetic。使用真实生产model/codecs/reducer，未伪造真实服务结果。13项检查：历史完整前像；正常两模型与恢复；缺46/47/BD/99/45、错误body、unconfirmed；全库存/宠/44/GP/budget/旧技能/位置；无结束不得以时间清除；自然尾BD与回退拒绝；heartbeat/未知写/180秒；重复未知raw；请求前缀/取消额外写；错误邻接MP/actor/result；代次/当前receipt；完整六请求前缀和重复99；输入不变。

- `check01.log`：3项失败，复用旧学习fixture的append会给47多写一份general捕获；改为生产实际capture分流，未放宽守卫。
- `check02.log`：3项失败，整数专用strict_equal拒绝合法`started_ms`浮点；先单独finite/time-bound核时钟，再对其它receipt字段保持strict_equal。
- `check03.log`：2项错误，调用既有`matches_transfer_record`误传bytes；修为其真实hex字符串接口，未新增raw例外。
- `check04.log`：10项通过。
- `check05.log`：补齐代次、当前receipt、HTTP前缀及错误原MP/actor后，13项通过。后续源码保持该SHA。

T1435作者另回报真实冻结两文件组合20项（旧17+新3含8失败分支）通过；该组合由其独占产物保存，本报告不冒称自己运行过。

## 限制

原包局部ordinal不冒充gateway RX序号；真实绝对值/原包只能证明观察到的变化，不能证明唯一游戏服务因果或持久化。没有减伤收益、Windows原表现、拒绝实服样本、所选保存或全局活动宠生命债修复结论。本候选遇未知/不完整结果直接停止，不提供重试/退款/自动恢复业务。
