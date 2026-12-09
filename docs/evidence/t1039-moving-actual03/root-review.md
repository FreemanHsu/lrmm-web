# T1039 actual03 独立离线审查

结论：支持本次epoch721唯一角色9对移动怪的实际成功收据，以及本入场截至最后快照的完整受保护资产核同。原driver因为不接受任何宠物BD而停止是已知窄审查边界；原失败记录保持，不改写为原脚本全通过。正常关闭记录721→722核同。**未验证保存、未修复或证明全局宠物vitals问题。**

本次仅离线读取 `var/t1039-moving-actual03/{report.json,packets.ndjson}`、当前未变产品/driver源及既有纯解析器。没有网络、角色、服务操作或主库修改。可重跑核对脚本：`/private/tmp/t1039-actual03-review.py`；详细结果：`/private/tmp/t1039-actual03-review-result.json`。脚本只向/private/tmp写结果，导入不调用任何登录或浏览器入口。

## 唯一施放与目标归属

- 四次且仅四次HTTP：login、slot0 select、owner-weaken、logout，均200；attempted只有cast，取消预览零POST。zone发送计数仅64=1、69=1、98=1；没有移动、普通攻击、经济、宠操作或重施。98结论来自实际发送计数和唯一请求，RX安全捕获本身不保存含私有身份的98正文。
- 确认前owner权威C=T=[47,168]，position_valid；目标4:9/resource1/entry_generation6/revision1，C=[44,168]、T=[48,169]。Python当前intent、完整冻结前像和实际HTTP body核同，目标确在移动；两端8格只是本次保守样本条件。
- 本次原99仅一条 `9909700109000000`，caster3/kind4/id9/skill9/result1，与原receipt及request_id/epoch/目标吻合。主人原MP首更新915→875，唯一相邻40扣费；随后875→897→915，不把结果MP897误读为未扣费。
- 原 `6e0980012ea90000000000` 唯一死亡为同目标4:9；cast_result同三字段、status1/hp0且receipt death_observed=true。最后failed_current目标已不在实体表，是其后原 `6d4a80` 正常移除；按6D的kind/id位布局解析，不套6E布局。死亡至最后快照没有同key再入场。此证据不推导技能9数值伤害或任意奖励归因。

## 全部主人与八宠逐包核对

对fresh_entry、before_cast、moving_target_before_confirm、cast_result、failed_current五个ready快照逐一按各自bridge_ms截止：

1. 原66重建主人所有原始字段，再顺序应用本次BD/B6，最终所有重建字段与该快照相等，包括全14 stats、HP、经验、级别、GP、实体身份和位置。
2. 原66之后完整八份原67加后续实际BC/BD/B6进入既有PetLifecycle；转换为完整公开行后与每个快照的全部八宠dict逐字段相等，包括generation、projection_revision、provenance、stats_current、原来源、设备、经验和14 stats。原66前36条预入场BC没有错误地带入新入场容器，原66重置边界与现产品一致。
3. 所有八宠原67完整120B从fresh到最后快照逐字未变；口袋宠所有字段保持。B6只更新当前投影，不伪造新的67保存证据。
4. 从fresh到最后快照共15条原BD闭合；仅ownerMP的一次40扣费下降，其他都是当前actor的HP/MP单调增加且不超max。没有其它stat、级别、复活、宠容器/身份或升级变化。

|对象/字段|fresh|确认前|cast_result|最后failed_current|
|---|---:|---:|---:|---:|
|主人MP|915|915|897（先875）|915|
|active0/543 HP|12996|13006|13016|13036|
|active1/2035 MP|712|731|750|788|
|active2/2034 MP|712|731|750|788|

以上是原BD实际观察到的恢复序列；没有仅凭增加方向就放行，也没有用“自然回复”替代逐包证据。其它owner/pet stats逐项相等。

三条B6为实际绝对值，不从旧历史或固定+300推导：

- owner actor3：1965490030347100→1965490030347400。
- active1：1965491745605108→1965491745605408。
- active2：1965491745605108→1965491745605408。

实际差各300，其他actor XP不变，均未跨next_experience。每一快照只取其截止前已收到的值；没有借晚包补前像。

在上述原字段重放全部相等后，才对**深拷贝**中已证明的XP/HP/MP归一化，调用未修改的 `owner_weaken_assets.check`。五份结果均safe=True、protected_differences=[]、requires_root_review=[]；没有计时差异需要豁免。GP/SP、所有物品、技能、设备、任务、宠原始字段和其它stats没有被宽泛忽略。原输入、原失败报告和原资产差异保留。

## 捕获完整性与证据限制

packets SHA256核同原报告：`567f91b4238e6a034e279fefb75b01eeffd796450c8d2f6b465aa05ddceab50f`。所有实际配置捕获opcode逐快照与receive计数闭合，包括66/67/BC/BD/B6/B8/6E/99、移动实体及容器/战斗相关opcode。

46在通用capture和skill_capture两处写入，实际同received_ms/同body `465000`出现两行；仅这一已证实重复折为一个接收事件，计数恰1。没有任意去重隐藏其它包。

入场65/CE与结果5F/92有packet_counts但未配置正文捕获，明确未作为原包解码证据；不从它们推导效果结束、隐藏值或保存。全部已捕获行均早于最后failed_current，没有最后快照之后未审查的捕获资产更新。最后结果不是全量网络抓包声明。

## 关闭与源码

report记载正常exact close：offline722，retry与epoch721不变、world/pending空、ready/connected false、latest空、zone0、handoffs空，last_close精确 `{epoch:721,complete:true,roles:[login,manager,zone]}`。本次独立核的是已保存关闭记录，没有访问当前网关fresh state；root另行核当前offline及lease释放。

actual03结束source_hashes_stable=True；本次核实际使用的runner归档 `docs/evidence/t1039-auth-stops/execution-script-next.py` SHA `8b32b0472500e34656b634d3dac5ac9f238f5c25e5eab87f3dcef9ec29949f18`，不把后续ignored runner新增observe-only视为当次漂移。当前关键driver/asset/parser源与当次source pins核同。

后续零业务加载可独立核新的原66/67及经验/生命状态，但尚未发生于本审查；同入场成功和完整资产核同不能代替保存、跨entry生命一致性或全局问题修复。
