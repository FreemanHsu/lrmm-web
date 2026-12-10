# T1245 · 1027固定升阶后端与9003普通provider

按 T1244 合同在共同基线2200a64d追加受限1027→袋内9003固定+1，并开放9003装备槽2的可信普通provider；旧1018→9004默认调用、随机0/2结果和public形状保持。未修改公共synergy会话/Standalone/UI、共享矩阵、原协议或实服。

## 实现与依据

- `synergy_capability(material_item=1018)`保留旧默认对象；真整数1027返回独立blessed profile，未知/非真整数返回None。`synergy_capabilities()`按旧1018、新1027有序返回独立深拷贝。validators保留旧默认参数，构造器签名保持，材料ID选择内部profile；交叉组合拒绝。
- 1027普通源完整八字段、count1..999、全部aux/duration0；9003单件、无时效、共鸣1..24并核可信provider。完整pocket冻结及唯一C4→材料85→目标85仍沿原实现；result0只生成目标共鸣+1。首次result2保留真实result并conflict，目标期望保持None，后续85/新68不能修复。5/6明确rejected；原public expected_after.material形状保持，不把该预测字段称实际消费。
- 9003 provider为type1/maxCnt0/require140/equip_type14、候选槽2/阻挡2、require0/0、duration0/type0、restrict2、ech6三项0，配置tag固定 `t1243-052a7984fb58375dd20148206d0048216d12f642de4b3e5b6afd2425c9658e65`。源是已真实核同的T1243完整3×52配置记录；hero0 mask仍201318434，新来源另以HERO_MASK_EVIDENCE_SHA256标明。三个旧provider和T387 tag完全保持；EquipmentSession只追加ITEMS中的9003，其余选择/共享锁/完整收据逻辑不改。

T1233原UpSynergyLv的正参数10000分支和T1240原9003穿装配置提供静态依据；本次没有新1027实服结果。历史815候选不是下一次操作参数；9004已25，绝不通过跨profile或降阶重演取得资格。

## 检查与原失败

命令：

`PYTHONPATH=tests/unit python3 -B -m unittest -v test_blessed_synergy_upgrade test_synergy_upgrade test_equipment_profiles test_equipment_intent test_synergy_upgrade_session test_equipment_operation_session`

最终83项通过，无skip，tests-03.log原样保存；直接新增13项。涵盖旧1018十类public与已归档T1218逐字段一致、真实813 C4/两85逐包重放后完整收据和pocket一致、新1027 code0/末件/5/6/矛盾2/partial/新68/非原子/冻结其它资产/交叉组合/严格类型、实际T1243 provider字段与SHA、槽2限制/等级/mask/占用门及原88/89纯模型。原内存Standalone/Connection夹具还完成9003槽2穿脱两笔85/BC/8A或8B，验证session确实发布confirmed，全部为离线合成包。

首轮44项中的唯一失败是新增纯模型测试误期待 `confirmed`；原EquipmentIntent实际正确返回 `assets_confirmed`，只有公共session在对应条件下发布confirmed。仅修测试断言、保留tests-01.log；未改该生产语义。第二轮82项全过；第三轮增加真实813原包public兼容测试后83项全过。没有为了通过测试放宽生产门，也没有将原T1227 failed改为成功。

## 真实模型fixture与分工

`var/t1245/public-fixtures.json`由新测试的 `public_fixtures()` 调用真实SynergyUpgrade.public生成，21类轨迹：旧10类、新11类。SHA256 `b39b1ace9e293938b4d821ac9fbcacfc4cc35cfd30dead6285d85db148850da5`。已提供root和T1246绝对路径；初次提供后fixture与模型均未变化。明确synthetic=true/actual_game_server=false；没有手造成功/历史host字段。

模型SHA256 `b2903cf2201c5c6d2645f53e0ec4a9b28289a976f0316d69c4b4d3ef78b7768d`。var另保留修改前源码SHA、旧public全轨迹、compatibility.json、全部原日志与产物指纹。单提交待root验收，不合并/推送。

root仍负责公共session按材料ID调用validator、Standalone多能力状态与dispatcher/HUD连线、正常页面集成及所有未来实服。此树旧公共synergy session尚按1018默认调用，新1027完整API需root接线后验收。本批没有SQL/HTTP/网络/浏览器/凭据/服务/共享缓存访问；没有更新实际部署或开启新游戏操作。收益/Windows/所选保存与活动宠生命跨entry欠项保持。
