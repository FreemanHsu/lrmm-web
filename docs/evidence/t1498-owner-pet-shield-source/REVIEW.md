# T1498 · 主人遮蔽术7/lv5 → 自有活动宠有限原链复核

结论：可沿现主人对宠强击链封闭增加第二个profile，不需要新的caster/owner/认证/API管线。7lv5与2lv7的关系、单目标正面效果、主人MP/共享CD、宠内部Apply及回复结构同机制；具体成本/时间/效果槽和目标掩码不同。终态仍最多`result_observed`（匹配99(1)+主人相邻恰扣50MP），`effect_observed=false`。本报告不是已实现、实服施放或当前宠效果证明。

## 原完整行及可信配置

原T692 `s_SkillData.MYD` offset656的16B：`ff0705320800320064190000581b0000`，`<6BHII>`依次为record标志255、skill7、level5、consumedMp50、maxTargetDistance8、targetRange0、requireSP50、continuityTime6500、coolTime7000。requireSP是既有学习/分点条件，不是再次扣50SP。

原` s_SkillProperty.MYD` offset264完整44B：`0300270192020709e981aee894bde69caf08743131313131313008743131313131313001050502a00f000000`。现原loader/可信配置投影为skill7/rangeClass0/positiveEffect1/effectIndex5/effectingStat0；普通和PK两串均`t1111110`。完整原行含旧记录格式字节，不把44B尾字段猜成新的玩法字段。

T697配置02SHA `802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb`，唯一7lv5完整33列精确为：

`[7,5,50,8,0,50,6500,7000,7,0,1,5,0,8,116,49,49,49,49,49,49,48,8,116,49,49,49,49,49,49,48,1,1]`

含8个data字段、5个property数值、两组长度8+8原字节、两唯一计数1。复用既有trusted self provider原数据作为配置来源，并独立加入本报告的own-pet关系原证；不能直接把self能力对象当目标授权。T697是已归档历史配置查询，不是新SQL或当前server内存观测。原两MYD及frm来源SHA在evidence.json完整保留。

## 请求、关系、消费和回复

T1466归档client0041cc68–0041cced与服务端080dfee0–080e00b5、XHERO::UseSkill080b3ae8–080b3b53共同路径不按2限定：主人请求为11B `98 03 07 target_slot:u8 owner_entity:u16LE private_identity:5B`。level不在该请求中，由真实已学等级确定；slot0..2、id是主人实体，非宠543/resource/代次。私有5B沿同连接GameClient取得，不暴露HTTP/日志；本报告未生成包含真实身份的98样本。

GetBattleRelation08079d90–08079e02确定主人kind3→同owner宠kind0..2是relation2；两mask的第3数字均1。normal与PK均允许此关系，但7掩码更广不授权本批远端/队友/怪物。既有目标存在/同图/存活/资源禁止位/地图射线检查仍适用（0807c13a–0807c182、08092040–0809208e、0807c271–0807c2c0）。切比雪夫8格含边界，不能自动接近或按同cell跳过归属。543资源禁止位的当前运行值仍未另证，最终成功由服务端决定。

主人CD分支0807cee7–0807cf0a写主人共享字段，不是每宠CD。7配置7000，实际write callback才占当前共享冷却；预约不消费。原基础7成功函数0804ded0–0804deda返回100，公式绑定0804d416–0804d424指向该函数；共同公式0804e650–0804e819仍有修正与随机，不叫“必成功”。原默认即时damage/recovery函数和完整绑定证明7与2均不新增即时伤害/恢复结果；不按名称编造宠BC属性变化。

主人成功MP路径0807ca02–0807ca31调SetAsyncSTS(11)，再共同单目标99路径0807c765–0807c7d8。99为8B，字段仍caster_kind3、target_kind冻结活动槽、target_id主人id、skill7、raw_result；末2B未初始化/不消费。无level/generation/request_id，单会话排他、原收据/目标代次绑定不能省略。沿原9A广播排除施放者的界限，不额外要求own9A。本次6个synthetic99只验证现parser三槽+1/14字段，不声称新的失败语义或实际收到。

## Apply、重叠、45/BC与可观察边界

属性选择0807bc02–0807bc45取得range/effect/stat；共同0807cd02–0807cdd0传duration、effect、skill/level到Apply两次。effect5落同一宠分支0807acf1–0807adbf：owner步长0x1da90、宠槽步长0x554、effect步长16，写内部active/expiry/value/skill/level/effect。2使用effect2，7使用effect5，不是把旧2槽重命名。

0807ad63–0807adbf比较旧expiry与current_tick+duration；旧expiry更长则返回0不重写，较短/相等允许写。它只是静态内存规则；当前公开PetView/原67没有该表。不能要求unknown effect5为空，也不能据缺45/BC推测无重叠。该内部路径没有Send/SetAsyncSTS/BC/BD调用。

0807c88a–0807c8d5仅在Apply返回真且target kind3调用start45；本批target0..2不满足。不得套self的MP+99+45三证，不等待宠BC/BD第三证，不将自然宠属性更新归因遮蔽。不能泛称整个协议45仅hero，本结论只覆盖本条start路径。

双证只证明消费和成功回复，不能区分隐藏槽是否实际替换、当前值/强度、剩余时长、到期清槽、收益、恢复/保存或原Windows表现。非1继续沿现保守语义：无消费/成功前缀unconfirmed，已有矛盾/消费前缀conflict；静默早退/缺证未决，不能新增失败退款分类或重发。完整14stats、owner与全宠自然向上BD/BC保护保持；遇额外下降/非vital/synergy/装备变化照旧停止，不扩生命容差。

## 当前产品缺口与最小接口建议（未实现，最终以root合同为准）

现`owner_pet_positive_intent.py`常量、codec、public、MP差值和99 skill均硬编码2/7/60；session capability、skills选择、expected门与CD也固定；client sender固定调用旧codec，Standalone单项能力只投影旧profile。因此“仅UI换7”不可行。

建议同模块封闭两项，不接受任意profile字典：旧`PROFILE`/旧默认及单项`owner_pet_positive_capability`逐字兼容；新常量建议`owner7-level5-own-pet-v1`：skill7、level5、target own_active_pet、mp_cost50、max_distance8、cooldown_ms7000、duration_ms6500、effect5。纯选择函数仅接受真整数(2,7)/(7,5)，其它全拒。模型可以追加keyword-only `skill=2,level=7`，旧调用/public不变；cost/99skill/public从冻结映射取，不能由HTTP传cost/CD/duration。

codec/client sender可追加仅2或7的keyword skill默认2（等级映射仍封闭且sender不凭HTTP建立授权），或root选两个固定sender；共享同一私有identity、实际write guard/callback，不新造身份处理。session在request_lock内按expected.skill/level选可信profile，预约/排队write前再次核同；冻结profile进入operation，连续性不能从当前UI选择偷换。在写回调使用该profile CD，跨2/7共享主人CD/ID/history/业务锁，旧ID不得换技能重用。

公共HTTP维持原endpoint与精确`{epoch,request_id,expected:{skill,level,mp},target:六字段}`。建议新增复数能力列表仅精确两对象，旧单项仍旧2；新列表缺失才旧fallback，存在但非法不回退；可用技能按真实完整skills过滤/禁用。UI新增封闭技能选择，选项切换撤销未发送预览、flight不能切换或重发；收据按自身skill/level解释，旧2历史不被新选择改成7。仅文字结果，不借7lv1本人shield动画或self45/current effect表。

最小后续验收：真模型2/7各成本与99交叉不串证；50/60错下降与自然增益/缺证；queued技能或目标换代零写；两profile同ID与CD共享；取消零POST及历史/迟到隔离；root首次仅fresh已学7lv5、完整存活静止活动0/543与ownerMP≥50，一次发送，完整原包/资产核并正常close。是否后续恢复另立明确目标，不借此声称活动宠生命债已解决。

## 历史885与本次验证

已读实际`var/t1489-completed01/report.json`，885三完整快照recovered_candidate_unvalidated/recovered/completed_before_close的skills_snapshot_complete均true、20条skills全同，唯一7lv5 allocated_sp50；活动0仍resource543/Lv200。末terminal_state是offline886/world=None，不能拿它当在线前像。这里仅核已有资格背景，不使用旧880或885的MP/位置/身份作为新发送参数；root下一次必须fresh。

`check02.log`通过20个归档原字节窗长度/SHA、7lv5原行/property/33列、已pin原ASM有限窗补读、885三技能快照、6个synthetic99。原EXE/ELF/MYD这轮未重读；来源是已归档原字节+同SHA既有文本反汇编，精确VA/end/hex/SHA在evidence.json。两个只读lookup错误与首check漏给无disassembly键的45窗补文本导致断言失败均保留，之后按真实schema修检查器，无产品或actual改动。

仅var/t1498产物；未实现公共代码、未读取私密配置、未施法/登录/SQL/网络/VM。完成停止。
