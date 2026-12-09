# T1068 route01 原切图与 timer 停止独立审计

结论：原 route01 保持 **failed**。四笔主人移动及003→057原切图均有完整证据；九个已知timer各−7符合fresh累计观察窗口，却被最近快照短窗错误拒绝。除此之外没有未分类经济资产变化。零NPC/召回/其它业务，正常退出752完整；不需要重回003重演已走路线。本审计不等于NPC300服务或整条route成功。

## 四移动及原入图

正常登录750，slot0/arlen1707/type0/Lv200，fresh003主人坐标47,168；四个同epoch750正常move POST目标依次39,173、31,177、23,179、21,179，各HTTP200且各有精确目标的原75。最后一条原75后是唯一750原B0；751新完整原66/八67/68/43及对应105确认057，落点175,81。

独立entry_proof分别核750、751的原包与当前权威；transition_proof核750→751恰+1、retry不变、完整新entry计数、8宠、entry_generation递增、到达区域、transport链。B1=0，仍同一zone20167/zone_connections1，无新handoff，原last_close保持此前attempt748。root cleanup在已证B0后采纳751上下文，但关闭归属正确保留本次attempt750。

report.moves只有3条，因为第四笔切图后资产检查先失败、未追加该记录；不能据数组长度称只走3次。四POST、四原75、唯一B0及完整目的entry独立证明第四次操作。全capture96条完整保留。

## 精确 timer 停止边界

初始fresh bridge_ms2276445542.620583；最后通过的资产快照2276451178.729041；实际抛错资产快照2276452894.397041；root最终在线快照2276453150.807541。

|观察点|距fresh累计秒|距最近通过快照秒|九项实际下降|
|---|---:|---:|---:|
|原抛错快照|7.351776|1.715668|各7|
|root最终快照|7.608187|1.972078|各7|

实际抛错为7 > 1.715668+5；即使用最终快照也有7 > 1.972078+5。累计则7 ≤ 7.351776+5，明确通过。原helper按原三快照调用独立复现 `Unknown or unbounded item timer`，见audit-01.log/audit.json。

九项均来自既有允许地址和item，原值在最近snapshot仍缓存未变，到新原68才集中显示累计−7：pocket0/940、3/1411、4/1412、7/1050、8/4225、12/1051；equipment1/9315、3/9001、11/9485。全部为正整数、正值、单调、位置/item和其它字段保持。

独立累计审计使用原helper(initial,initial,current)核完整资产，另外保留真正previous逐项核 `0 < current <= previous <= initial`、九地址/item及累计界，未修改生产helper或伪造快照。此原件支持root删除那一条错误的per-snapshot timer限制：最近状态采样时间并非timer字段最近刷新基线。保留累计初像界、正值/单调、已知item、完整字段和1800秒总界仍是必要条件；不能因此放开到期归零或任意下降。

## 八宠及全经济资产

750→751八口袋各120B完全一致，**本次不需要使用96..99例外**；地址、92..95及全部其它字节保持。全decoded宠物成长、经验、装备、生命/上限也保持，零活动宠。trigger到root最后在线快照完整宠物对象及资产全等，没有后续漂移。

主人GP4169084835、XP1965490030347400、HP39543/max39543、MP915/max915、自由点及其它受保护字段保持。19条pocket物品与11条装备除上述duration外完全相同；20技能、SP80、任务169:1（165/167缺失）、合成/原44不变。独立累计完整资产比较仅分类地图/已知timer，没有其它经济差异，没有伤害/死亡或生命损失的新观察。

runtime引用preparation03 report与root-audit两个SHA均核同，起始offline749与准备正常结束相接；独立重算prepared→750的资产mapping与原报告相同。前序活动生命保存债务不因当前八口袋全等而解决；此审计不执行SQL、不宣称保存通过。

## 零NPC、尾包、关闭及来源

POST恰login/select/四move/logout，NPC300所有used标志false；终态zone发送计数只有100×1、105×2、114×4，无A6或其它业务。原capture最后一条是057远端实体6A，发生在失败快照前；最后在线快照后无原capture尾包或新增经济证据。

752/retry0/offline、connected/ready=false、world/pending=null、latest=[]、zone_connections0/handoffs=[]；last_close明确attempt750的login/manager/zone完整关闭。errors=[]，normal_close_verified/ended_offline=true，root_action_required=false。原报告仍failed。

runtime/lease/raw/执行root归档SHA与原report逐一核同，report/runtime 533份driver源映射相同，审计时当前533源及205backend SHA均一致。本结论记录于后续修改发生前，不把之后修改的新文件当本次运行源码；未检查或操控实进程。所有dispatch UTC位于lease，运行21:12:27.022682Z至21:12:39.310736Z。

- report SHA256：00dacc2a3e78a374a63f6e8b1af0e1c00a2ed24dbf3537875bc5fbc30d83af30
- raw SHA256：e475f8309a493e328a88cbfc42118a413f8ab7d8f23b82790ea4d9d5bd4e3d14
- runtime SHA256：aef4ed1aaff3da102c54edc9cc21615d1147d6cadec10cb6924c4ab377a41a67
- lease SHA256：99821857bc560760413e4f0d83be581edf2201c5e14884f34ee0c34ddcdbf451
- 执行root SHA256：693e605227b320b1ca3982fe2d04b53bd6b20daa106678a51339965fc8b69294

产物：audit.py、audit-01.log、audit.json，含两个完整原entry、B0 proof、4移动原证、原短窗拒绝、累计审计、九timer具体值、全八raw比较、全部最终保护资产及材料引用。复现依赖原未修helper；后续修复会使“原拒绝”断言不再成立，日志仍保留首次实际结论。无实服、HTTP、SSH、进程、凭据、主库修改或新机制研究。
