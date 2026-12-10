# T1202 · T1201根封装有限只读审查

修后候选 `var/t1201_root_runner01.py` SHA256 `398150ba9e312138f7b8e119972dca8f3f00b1d2fa4244294cc173a764eedf34`，与T1198树driver `6345e9af`配合的有限检查通过。仅输出var/t1202，未改封装、driver、公共代码或其它var；未执行main/build_session/attest、任何HTTP/浏览器/网络/凭据/SQL/服务。CROSS待T1200独审，不将暂缺文件算产品失败，亦不声明完整现场可执行。

## 发现与root已修复

1. 初稿调用不存在的`flow.refined_evasion_quote`会在首次buy准入前失败。root已改为 `RefinedFlow.purchase_quote(SimpleNamespace(evasion=True),catalog,item)`，与T1198固定201/877方法一致；纯假状态调用已验证，无新纯函数或driver堆栈。
2. 初稿move门仅`len(receipts)<2`，允许已登记buy但尚无confirmed边界时继续move；即使完整资产仍前像，未知购买也不应进入后续业务。原审查读到f14ed6d6版时已报root。root修后增加buy数量==confirmed数量、open==close及`2*confirmed <= close <= 2*confirmed+1`。27项根policy探针验证pending买后拒绝move、confirmed但未关店拒绝move、第一次quote关闭后可以再次正常approach，两个商人仍正常完成。每商人计数从上次buy之后开始，全部<=24且每段<12派发门保持。

root另在asset_gate新增全部877阶段严格budget守卫，补足acquisition共享资产投影不含budget的边界；普通75本身不是budget变化豁免。prepared仍有T1197对应保护。未知effects/budget变化保留原failed，不能自动套T1176尾段例外。

## 有限通过证据

`probe.py`只AST提取真实RefinedOwned类；Base鉴权/transport、exact、source hash、asset_gate明确替身，未绕称整链实测。实际固定quote/selection来自T1198真实driver，完整状态来自其合成unit夹具。`probe-02.json`27项全部通过：两商人依次4open/4close/2buy（第二次purchase后的最终close仍归属NPC57）；已有附加201不阻止新普通201，prepared准确选普通slot20而非旧slot19；第三open、第二C3、未知resync、第二resync均拒绝；cleanup_only只委托logout；completed boundary错UUID/重复UUID不能认领收据。修后wrapper副本保存在reviewed-wrapper.py，纯审查证据而非运行候选。

`ownership-probe.py`直接调用既有真实OwnedSession.guard，只有route和source-hash纯替身；ownership-01.json三项通过：跨path fresh UUID复用拒绝；进入可能发送前先清armed并登记requests；transport异常后不能未重新arm重复发送。未发送任何网络请求。原probe-01因审查脚本漏传require消息参数而失败，原stderr和原脚本完整保留；不当作产品失败，不覆盖。

静态核查继续复用原T1176→m.make_session/auth/filter/recovery/normalclose：auth路径由原Base验证精确selection归属，重连只adopt已验证自有context后cleanup；正常close先清armed、完整login/manager/zone角色close对齐attempt/public epoch，无重试。prepared只有完成receipt后一次resync，dispatch先预留resync_stages/recovery；未真正continue时Base.guard恢复临时标记，进入可能发送后不回滚。root prewrite arm与dispatch均复核当前资产/租约/来源；OwnedSession末次派发核全source闭包，logout保留原安全清理规则。

lease静态保持root/active/character/slot0/phase/mode/purpose/运行PID绑定；slot、PID及全部预算为真int；600秒issued/expires差严格核，UTC与120秒准备新鲜窗、runtime/lease/source/部署SHA及offline predecessor/last_close精确核同。未执行真实租约或现场attest。

## 原包职责与未覆盖范围

T1198普通购买先执行实际区间85/BE唯一性、真实OrdinaryPurchase重放及全袋/receipt核同，再completed回调；877施用先执行唯一有序material85/C4/target85、唯一C3计数、真实EquipmentEnchant与全袋/GP，再completed。root回调再次核完整before/after、公开receipt和同request_id的唯一已登记POST，之后资产归一。正常冻结driver链没有缺失原包检查。

**目前root回调本身不独立重读/重放原包，而是依赖冻结driver先完成上述验证。** 这点已明确报root：若T1196“root原包边界”要求独立第二道root复核，最小应在completed处分支复用现有真实proof并绑定当前UUID/body与(before,after]原区间，不应仅信report中的proof字典。本报告不把不存在的第二次root原包复核写成已通过。其它原证/cross-entry映射/当前部署/真实失败切点、正常Chrome、SQL保存均不属于这次纯离线审查结论。

源码SHA列表source-sha256.json绑定读取版本；本报告之后若root再改执行源，需要针对该改动重核。有限审查完成，停止待root决定是否增补独立原包门。

## 新原包门复核（03，原发现保留）

root随后新增fresh独立entry原包复核，以及completed前独立重读并重放现有proof。读取b00807ba9e1e512d3b1d084d7f6b17ca0d353c82151ebc79275e4467ba6644bc版；raw-probe-03.json使用真实模型和真实proof、仅packet_rows返回合成RX与owner/assets外层替身。13例中12通过；purchase同UUID但请求expected_resource被改57仍接受真实201收据并进入asset_gate，说明独立root购买重放尚未绑定完整请求body。enchant因已有refined_selection/body核验会拒绝。已报root建议按before catalog/固定item重建完整body并strict_equal；这不抹去正常driver原本在dispatch核body的事实。原结果保留，待最小修正复核。
