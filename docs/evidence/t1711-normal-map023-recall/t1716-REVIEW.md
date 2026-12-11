# T1716 actual942 独立有限审计

结论：`independent_actual942_recall_and_equal_bc_verified`。真实一次召回已确认、末态六口袋完整；原 `failed` 保留，原错误是 recall_only 健康门把召回区间内等值 BC 一律拒绝。未重发、未重登录，也未使用 T1715 修后检查器冒充原运行通过。

## 原源与精确重放

- 原执行 tar 的 616 个文件逐成员 SHA 与报告完全相同；4 个 opaque 历史 tar 仅按外部 SHA 核同，不称其为本次执行代码，也未解包嵌套历史。
- 原 `fireball_growth_assets.py` SHA 为 `0da21ca83034a71d177bceaa9299ce4c33f0268fadf0880b56b76103c469fd25`。审查时公共文件已集成后续 T1715 `8912eed8…`；`audit01.log` 原源比较失败保留。审计随后从原 tar 提取原模块，只用原字节执行。不是实服期间来源漂移。其余指定生产 reducer/桥来源核同。
- T1707 `compare_fresh` 重算与报告一致：942 原 active67/current fresh HP **180**；未把后来的 BD182 用于修饰初始保存前像。真实 `bd000ab600` 在 fresh 后，T1713 原同 entry 证明将其重放为 182，成长 ledger 初始化才是 182。
- 4 份已保存 root growth proof、2 次 arm/dispatch prewrite proof 精确重算相同；唯一实际 dispatch/body/UUID/HTTP200/reply 均绑定。

## 召回与误拒

原守卫在召回候选的健康门复现同一错误，尚未到 motion HTTP registration。审计在此明确分界，单独调用原生产生命周期、原 `_wire_events`、完整 `growth_assets`、健康历史以及真实 MotionLedger 注册/验证，分别核召回候选与最后完整快照；没有修改原 `check()`。

实际唯一召回区间 BC：

`bc0000001c001000280030000400040005000f000c00b6003a00b6003a0000`

其 14 stats 为 `[0,28,16,40,48,4,4,5,15,12,182,58,182,58]`，与原发送前像/expected_source 逐项相同，末 synergy 也相同。该 BC 在实际 dispatch 后、`53 00` 移除之前；之后真实 `8E` 与新口袋 `67` 完成召回。并非允许任意 BC，也非用新 entry 补 ACK。

末态为六口袋、208 在 pocket1，HP182/MP58/XP75069；owner XP67239、GP8375576及其余完整主人/宠物/库存/技巧/技能/任务/计时字段经过原完整资产比较。零移动、召唤、攻击、成长结算或经济消费。出站 8C 证据是唯一真实 HTTP 与 send140=1，不声称捕获了原出站 payload。

## 捕获、身份、关闭及边界

4 HTTP 全200：login/select/recall/logout。认证原 metadata 为941 manager0后942 manager1，选角16/slot2；不隐去这次认证重试。正常 offline943、close942 完整 login/manager/zone。运行12.259546秒。

39条原捕获/38条 logical（原46双捕获）；RX计数另有0x65和0xCE各1未记录payload，明确不称全部RX载荷闭包。最后完整快照之后有两条已知远端 kind4 的78，生产可见性解析核同，不改变自有资产；未复建尾后完整 world。

root released lease 的 report/raw/root-audit SHA及943/正常关闭绑定已核；这是对根现场记录的离线核验，不声称本审查亲验服务。只确认939→942严格 fresh 保存边界；召回后再登录保存尚未验证，长期生命回退债、全保存与 Windows 均未据此解决。

## 可复现产物

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1716/audit.py`

`audit03.log` 成功；`audit01.log` 后续源集成差异、`audit02.log` 已成功原逻辑重放均保留。`audit.json` 为机器结论，`replayed.json` 为实际证明。所有输入/产物指纹见 `manifest.json`。本批只写 var/t1716，无公共修改、Git或现场操作。
