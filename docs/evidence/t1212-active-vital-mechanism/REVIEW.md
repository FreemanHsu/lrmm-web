# T1212 · 活动宠生命跨入图回退的最小机制结论

**没有足够证据实施网页协议修复。当前最小可证伪假说是：活动宠加载时，原服务端在协同加成尚未建立前调用 SendRefreshSTS，将较高 current HP/MP 按当时基础 max 夹写；随后 max 增加，但被夹掉的 current 不恢复。** 新原BC在首67之前已经给低值，网页不是将高服务器值显示成低值。此为原静态机制与多次真实原包吻合，尚未追踪当前服务同次load-input→clamp入口/出口，不能称已证明当前运行根因、服务器规则正确或持久化已修复。

本轮只读既有原证及两份固定原版二进制，未登录、发包、SQL、访问网络、控制服务、instrumentation、改服务器/数据/公共源码。只写var/t1212。FEATURES有效欠项继续保持。

## 最近两份完整相关证据：746 与 748

选择 T1068 preparation02 和 preparation03：它们是此欠项最近两份具有完整活动2035/2034入图原链的归档；之后T1086/T1098是不同低等级宠召回后口袋保持，不可代替同一问题。另读取preparation01末尾作为02的真实前值，不能只用旧UI快照。

|链与活动源|前次最后实际MP|新entry前11条BC MP/maxMP|第12条BC与首67 MP/maxMP|首自然BD|
|---|---:|---|---|---:|
|744尾→746，slot1/2035|750|712/712|712/1083|731|
|744尾→746，slot2/2034|750|712/712|712/1083|731|
|746尾→748，slot1/2035|731|712/712|712/1083|731|
|746尾→748，slot2/2034|731|712/712|712/1083|731|

746原67位于capture行27/28，首BD行57/58；748原67行27/28，首BD行53/54。HP均65535；两个fresh快照的**完整14stats**用原BC/67/BD按received_ms截止逐项重放核同。原raw SHA与report.raw_sha256全等。这里没有用origin原67冒充后来current值，也没有把731→731的表面对照叫保存成功。

preparation02仅login/select/logout，零召回、药品、技能或resync，正常746→747；此前744已正常745退出。原failed是独立口袋record96..99门，不能覆盖两活动源的生命债。preparation03正常748→749；回退发生在两次召回前。其后召回产生源MP/maxMP到509的BC/53/8E/67，是另一个已证撤协同clamp，不能解释入图时712，也不能把入袋后核同作为修复。

因此“只有web resync abort才导致该回退”已经被普通退出→新登录的原链否定；“网页漏解析BD/67导致低显示”也与原包低值和完整快照重放不符。正常本地close仍不等同数据库保存ACK。

## 既有登录前SQL补充的强度

T1007 `active-pet-prelogin/selected-save.json`：offline646，2026-12-09T12:59:26.048480Z，complete/console_logged_out/source稳定均真，活动slot1/2035和slot2/2034的DB MP均731。之后实际648原包也是11次712/712基础BC、最后712/1083、首67 MP712、自然BD731再750。

本轮重新核该所选观察与648原包，**没有再次查询SQL**。它至少证明“数据库从来不保存高于712的活动MP”是错误的泛称；但646观察与648首次BC之间没有同次数据库返回对象/保存队列屏障/运行指令记录，不能拿这次离线读数冒充648真实load-input731。旧T747正常退出后再登录再查SQL的时间倒置也不能补这个缺口。

## 有限原机制与客户端职责

本轮核原ZoneServer SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，逐字重核9个已有T870/T874窗口，没有新全服反汇编。关键关系：

- B=XBATTLE_HENCH，H=B+4。当前HP/MP为B+0x76/+0x78，等于H+0x72/+0x74；不是max字段。
- 保存快照 `08056ec9..08056ed9` 将H+0x72/+0x74写U_DB_HENCH+0x50/+0x52。正常注销路径状态1→2后仍可排保存快照；保存consumer对hero和hench分别执行SQL，主人保存不能替代宠物保存成功。
- 加载 `0806251d..08062571` 将实际hp/mp列写同一H当前字段；没有已证“客户端另发HP上报”前置。
- `SetHero 080b6c3a`先调用OnEndGameDBLoad，`080b6c45`之后才SendInitData。
- `OnEndGameDBLoad 080acb6e..080acc94`逐主人装备加入后立即RefreshHenchData，循环结束才建立活动宠协同，再最终刷新。当前11件主人装备与真实11次基础BC相容，但不是运行调用栈实证。
- `SendRefreshSTS 08092b9b..08092bb7`：比较current与max，若较大，直接写回对象current=min(current,max)，再构造BC。不是只裁剪显示或临时封包副本。若实际入口MP731或750而当时max712，必然夹为712；随后max1083不会自动补回先前current。
- 67构造复制该stats，所以首67和此前BC同低值是自洽的。

原MixMaster.exe SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，本轮重核T116三个固定接收锚：67复制14stats（0041d45b）、BC读取28字节到同stats区（004031ab）及更新调用（0040320b）。原客户端接收相同服务器序列也会更新相同低值；未见支持网页跨67保留旧HP、伪造current或补发写入的依据。

**原Windows正常退出的完整发送链仍缺证。** 现网页正常logout cancel/await runner，再由finally await client.close、关闭全部writer及wait_closed；resync预先abort zone，随后仍先close旧client再进入新attempt。该顺序排除了“本地close尚未等待就创建新client”的简单解释，但没有证明它与原Windows退出协议完全等价。不能把本次有限接收/保存窗口中未见特殊包，泛称原客户端绝无退出通知或保存协议。原退出按钮→网络发送/关闭的完整调用图、以及同路径Windows有限TX记录均尚缺；本任务没有扩展该链研究。

## 一个下一诊断边界，和明确的可证伪条件

建议只推进**同一已授权重入中、一个当前活动槽的真实loaded current/max → 首次SendRefreshSTS夹值前后**，不再重复药品、治疗或“普通退出会不会回退”。最小数据为同一角色/槽/resource、实际运行镜像指纹、load返回HP/MP、第一次clamp入口HP/MP/maxHP/maxMP及出口四值、关联首BC/67的时序。不要记录账户票据、任意内存或其它角色数据。

- load/入口高于基础max，出口降到max，后续BC/67一致：直接支持这次加载clamp根因，可据证据决定是否属于原服务兼容行为或服务端待修问题；仍不是网页应造包的理由。
- 真实load输入已经712：该次clamp不是首次降低点，最小下一定位转到同宠退出快照→实际保存结果/后续覆盖；不能继续用基础上限巧合当根因。
- 入口较高、出口未降低而BC已低：否定已定位函数就是这次变更点，需要检查同一次已核运行调用关联；不扩大为任意“服务器bug”。

这只是未来root另行审批的建议，**本任务不实施服务端instrumentation、断点/暂停、重启、GM或DB写**。优先使用已经存在且能绑定同次事件的非秘密加载/保存诊断；若没有这些数据，当前授权内不能补出运行根因，保持未决。现在slot0八宠都在口袋，不能为了研究擅自召唤或干预主线。

可复用现入口：`tools/check_pet_stat_selected_save.py --active-pet-vitals`已有固定三槽离线数值观察，但只适用其精确当前前件，不能把现在全口袋拿去运行；`tests/browser/observe_owned_session.py`/既有root正常观察封装负责后续明确授权的零业务fresh/关闭及原包，已有capture可保存首66之前的BC。本轮只读取其既有证据，不运行入口、不新造driver。单独客户端正常退出发送链核查只能有限定位上述缺段，不能补造未经证明的同步动作。

## 验证与交付边界

`PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1212/check.py`通过：4份固定会话原raw SHA、最近两entry及648/744补充、每活动宠12条初始BC/首67/BD、fresh完整14stats、原9服务器窗口/3客户端接收锚。没有运行原程序或触网。check-result.json保留具体原行号/完整stats/包字节/窗口SHA与限制。

首轮本地重放脚本将临时current列表与事件stats共用引用，后续BD覆盖了已存第一BC值，断言失败；已只改为深拷贝工作列表，原 `check.failed01.py`、`check-01.log` 保留，check-02.log通过。原报告/原包未改变。所有输入与产物SHA见SHA256.json。

最终状态：活动宠HP/MP跨入图/恢复/重登回退 **未解决**；未证网页遗漏的正常写包，也未最终证明当前测试服具体持久化执行故障。自然回复、召回clamp、口袋核同和所选旧SQL分别保留，不互相替代验收。有限研究结束，不阻塞root其余功能。
