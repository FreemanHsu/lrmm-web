# T1202 · T1201根封装最终有限只读复核

最终候选 `var/t1201_root_runner01.py` SHA256 **730fa57d7b9c9f399a5f0e937a9c6d3adb84c8fc5a97db940c9a261adae3d713**。本次发现的三项已由root修正；最终27项根policy＋13项真实模型/原包proof片段均通过，另既有OwnedSession.guard的3项纯route检查通过。未发现本次新差异内尚存阻断。不等于实服、完整root/main/鉴权或跨entryCROSS已经实测。

只输出var/t1202；未改root封装、driver、公共代码或其它var。未执行main/build_session/attest、HTTP/浏览器/网络/凭据/SQL/服务。T1200的CROSS单独审查，本次仅核root调用接口与source闭包，不把其准备过程视作产品失败。

## 原发现与修复

1. 初稿不存在的`flow.refined_evasion_quote`已改为现 `RefinedFlow.purchase_quote(SimpleNamespace(evasion=True),catalog,item)`，固定201/877、数量1、tax100及各自价格上界保持。
2. 初稿move门仅`len(receipts)<2`，已登记buy而未confirmed也可能继续move。修后要求buy数==confirmed数、open==close且`2*confirmed <= close <= 2*confirmed+1`；pending/confirmed未关店拒绝，第一次quote正常关店后仍能再次approach。所有27项修后policy检查通过。
3. root增加独立原包重放后，purchase曾只绑定UUID、不绑定完整body：同UUID请求商人resource改57，真实201收据/85+BE仍进入asset_gate（raw-probe-03.json保留）。最终版先用before catalog/固定item quote重建完整epoch/npc_key/expected_resource/revision/slot/expected/request_id并strict_equal，再执行one_command157与真实proof。13个原包片段最终全过，错误body/UUID、缺包/多包/旧epoch及enchant乱序均在asset_gate之前拒绝。

原REVIEW-02/03、reviewed-wrapper-02/03和各失败文件保留。probe-01是审查脚本漏传require消息参数的错误，原stderr与原脚本保留，未当成产品失败。raw-probe-03为实际根守卫缺口的复现，不被最终通过覆盖。

## 具体通过边界

policy探针只AST提取真实RefinedOwned类，Base鉴权/transport、exact、来源hash、asset_gate均是明确替身；实际固定quote/selection来自T1198真实driver，完整状态来自其合成unit夹具。它验证两商人4open/4close/2buy、第二笔后最后一次close仍归NPC57、旧附加201保留、prepared只选新普通201、第三open/第二C3/未知及第二resync拒绝、cleanup_only只委托logout、错UUID或重复UUID无法认领收据。每商人12步和总24的根门已读；27项结果见final-probe-04.json的policy_checks。

原包探针使用真实OrdinaryPurchase/EquipmentEnchant收据及真实RefinedFlow.prove/refined_enchant_proof，只替换packet_rows为合成RX与外层owner/assets。两笔购买共用固定分支，片段取201完整85/BE代表；同时完整policy覆盖877报价/请求。13项包括合法购买/施用、缺包、多包、错body、错UUID、旧epoch、施用三包乱序。拒绝时self.receipts和asset_gate都未推进。没有把合成包称为实服或把raw ordinal称为SSE序号。

ownership-01.json直接调用真实OwnedSession.guard：跨path fresh UUID复用拒绝；可能发送前先清armed并登记requests；transport异常后未重新arm不能重发。只用纯route及source-hash替身，没有网络。

静态继续核原T1176→m.make_session/auth/filter/recovery/normalclose复用：auth精确selection归属；自动恢复只adopt已证自有context后cleanup；正常close清armed，login/manager/zone完整close与attempt/public epoch对齐且零重试。prepared仅confirmed后一次resync，dispatch预留标记；未进入continue可恢复临时标记，可能发送后不回滚。root在arm和dispatch均核当前来源、租约和资产，OwnedSession末次派发核完整source闭包。

lease保留root/active/character/真int slot0/PID/phase/mode/purpose和固定预算；600秒UTC有效期与120秒准备新鲜窗、runtime/lease/source/部署SHA及offline predecessor/last_close精确核同。没有真实lease或现场attest。新增prepared source闭包包含本次acquire report/audit/raw；CROSS clock_start/current_fresh使用T1200接口，未在此复审其离线时间数学。

## 最终独立原包门与资产职责

root constructor保存唯一raw_offset；fresh独立读本次完整entry原包并与driver入口proof核同。completed在self.receipts更新及资产归一之前独立读当前完整raw：purchase核完整请求body、唯一157并复用真实85/BE重放；enchant绑定完整请求body/profile、唯一195及有序85/C4/85。正常driver自己的证明仍保留，root不再只信report内proof字典。

root asset_gate对acquisition和prepared全部快照严格冻结真int player.budget；普通75不是budget变化豁免。其它未知effects/budget变化保留failed交独立尾段审计，不能推广T1176旧例外。T1197真实helper自身测试另有40项，T1198真helper整链另有21项，本次不重新冒领为本探针执行。

最终执行源SHA见source-sha256.json，全部审查产物SHA见sha256.json；reviewed-wrapper.py为最终只读副本。后续执行源若再变，结论仅适用于此SHA。本次有限审查完成并停止。
