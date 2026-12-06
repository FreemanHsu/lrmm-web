# T101 · 单件806购买partial恢复探针准备

2026-12-07，root分派的有限准备任务。仅拥有 `tests/browser/test_shop_purchase_recovery.py`、`tests/unit/test_shop_purchase_recovery_probe.py`、本任务单；未修改公共app。参考既有selfheal恢复探针/离线测试、购买pure/session模块及CURRENT/CONTRACTS。**只准备并执行离线测试，未运行main、18800、任何账号/真实API/游戏/console/SQL或网络。**

root通知：T099真实购买被自动审批阻止、等待授权，仍是原30物品/8宠/4172224935GP；没有首笔9D或可用的购买后31件基线。T101不会制造这些前置证据，也没有实服执行授权。

## 探针行为与入口门槛

使用 `StandaloneBridge` 子类，不开HTTP监听，不操纵公共网关。导入模块不读账号、不创建目录或连接；CLI必须同时提供 `--allow-one-real-purchase`、`--exclusive-root-lease`、`--baseline-report`、`--baseline-save`、`--output`。输出仅允许仓库 `var/` 下全新子目录，既有目录拒绝复用；timeout限制1–60秒，各等待独立有界。

实服入口为未来root独占操作准备，**本任务没有执行下列命令**：

```sh
.venv/bin/python -B tests/browser/test_shop_purchase_recovery.py \
  --allow-one-real-purchase --exclusive-root-lease \
  --baseline-report <已通过的T099报告路径> \
  --baseline-save <已通过的T098-after报告路径> \
  --output var/<全新T101执行目录>
```

基线要求：T099 passed、实际服务器、非synthetic、正常offline、源码稳定、9d_audit.total=1；T098 tool/mode=after、passed、read_only、console_logged_out、输入指纹稳定。T098必须指纹绑定所传入的同一T099报告文件。最终T099在线完整库存/宠物checkpoint与SQL after全部物品稳定字段、宠物位置/种类、金币一致；核实首笔新增普通806与原30物品/8宠serial核验结果。严格要求31物品、8宠、4172224835GP，当前30件基线不会通过。

CLI才读取18800只读state，要求offline/disconnected/not-ready；不对该网关发送任何操作。独占lease flag是root已持有操作权的显式声明，并不是跨进程账号锁。随后只由本探针自有bridge登录，完整在线快照再次比对全部31物品（包括第一件806）、8宠的已解码稳定字段与固定金币；当前商人66/地图111读取一次目录，固定806/base100/tax100选一行，调用一次buy-one（100GP）。不移动、使用、出售、装备、操作宠物或fault公共服务。

`purchase_attempted`在调用实际购买校验前消费，失败也不能再次调用或arm；生命周期9D计数独立于epoch/per-session packet_counts。正常恢复、正常重登都不再次调用购买API；成功时断言9D总数1、目录9B总数1，zone发送仅允许69/9B/9D（认证与空保活不计入动作清单）。

## 真实切断边界的实现

在 `Probe.on_packet` 前绑定 armed购买的 epoch/client/world/zone/shop_flow 与同一request_id/pending对象；委托真实 `StandaloneBridge.on_packet` 完成解析、背包投影及pure观察后，才检查是否为原空槽普通806×1的85。要求该op仍pending、inventory_observed=true、slot相符、gold_observed=false、gold_received=false、当前金币仍为发送基线、生命周期9D计数恰好1。

仅此条件记录 `cut.json` 与增量report，然后abort自有zone，并抛 `ConnectionResetError` 退出当前GameClient接收帧循环，阻止已缓冲的下一条BE应用。不能仅abort后继续处理缓冲帧。

BE先到（包括同值BE）、全量68、错误/已有806槽/删除等85、非法包，或NPC52导致购买context提前终结，都记录boundary_failure并停止desired重连，不生成成功cut样本。未知超时不会再买。旧epoch/client/world/zone/flow或不同request不产生cut，也不abort替代连接。

自动恢复和一次正常logout/relogin后，只检查新快照中的32物品/8宠/4172224735GP。保护原31件全部稳定字段及8宠；原物品duration允许自然流逝，新购806仍要求duration0。旧购买必须始终 `unconfirmed`、`inventory_observed=true`、`gold_observed=false`、`gold_received=false`，并以prior_session展示；新快照/BE不能倒填旧成功。若服务端最终未产生预期资产，报告失败并正常清理，不补买。

事件日志仅白名单phase、gold、inventory_delta、shop_operation；不写原始包、认证身份、token、通用snapshot或任意transport异常文本。任何失败都保留已有cut及checkpoint，finally对自有bridge执行有界logout、取消自有timer并记录ended_offline；checkpoint或phase日志写失败也不能跳过真实logout。根仍须另做正常下线后的只读SQL serial核验，本探针本身不读取或证明新存档serial。

## 离线验证

运行 `.venv/bin/python -B -m unittest discover -s tests/unit -p test_shop_purchase_recovery_probe.py -v`，初次交付前 **18 tests PASS**。全部使用合成31件/8宠世界，patch socket禁止网络，真实Probe→StandaloneBridge→购买pure/session应用；没有调用main、账号配置或产生真实事件。

覆盖：正确85应用后raise让下一缓冲BE未执行；unarmed/无pending无cut；错误85/已有806/删除停止；BE先到含同值/异值失败；全量68不是购买ACK；NPC52结束context停止；epoch/client/world/zone/flow/request逐项隔离；仅一次arm/购买与跨epoch计数；真实set_phase/reset购买entry在两次合成新epoch保留旧unconfirmed证据；首件806/原装备/宠物/金币保护；非法85；cut写盘错误仍abort；cleanup/phase日志写盘错误仍关闭真实自有runner；导入无副作用、日志不泄漏任意身份字段；有界wait；基线T099/T098状态/字段及文件指纹关联。

两文件用内存 `compile(source, filename, 'exec')` 检查通过，无pycache；限定文件 `git diff --check`通过。本轮初测公共源码为 `gateway/standalone.py` SHA256 `c9a16fa4bb120150135115b5971dc704a6441b6cbbbeb2feb7cdcad5553edd25`；收到root的T104稳定通知后，在新SHA `6465d244b2e1d0a9f6398fca95b0b2435012407f981ce4be7f462f014834f98a` 上重新执行T101全部18项，仍全部通过，两文件重新compile通过。

最终交付指纹：

| 文件 | SHA256 |
|---|---|
| tests/browser/test_shop_purchase_recovery.py | `bbe86b895e12683a6b5a90f747ba289a9ed8ec46e00b6d49fe3cd97527203543` |
| tests/unit/test_shop_purchase_recovery_probe.py | `d0b8afd3b83e3d986452825a30e770e28e0d6e5fa66bf3db5eaf80cf34590c1c` |

## T104 · 额外独立有限复核

依据root后续明确分派，只读审查 `gateway/standalone.py` 的T104 diff、`tests/unit/test_economic_send_ownership.py` 与原库存session上下文；未改公共代码或测试。复核源码SHA为上述 `6465d244…`，测试SHA为 `526fcf30cc39c2ebf9eefb5d30cb3471aca4c53b79a8c8711b3dbd502e87c031`。

本次有限复核未发现新具体缺陷。`submit_economic` 在发送await之前捕获 epoch/client/world/zone，并使成功、异常、取消及timer都使用同一current守卫；取消当前pending时标unconfirmed并恢复自有连接，之后仍抛CancelledError。旧上下文不改新世界或abort新zone。confirmed先于发送错误/取消时不降级；发送返回后仅仍为当前pending对象时建立timer。`observe_inventory`/`observe_item_hp`先检查当前request缓存status为pending，再进入pure观察，已unconfirmed的缓冲槽位/HP不能升级旧结果。

运行 `.venv/bin/python -B -m unittest discover -s tests/unit -p test_economic_send_ownership.py -v`：**4 tests PASS**（内部包含epoch/client/world/zone × success/error/cancel/timer矩阵）。另通过stdin调用既有合成fixture，独立重放confirmed先于send正常返回、confirmed先于send抛OSError两例，均保持confirmed、仅一次发送、无abort且无timer；未添加测试文件。该结果只是离线提交器隔离复核，未扩展为真实背包移动/药水恢复或全部经济功能验收。

## 未验与交付限制

没有首次正常购买实服结果或可用after-SQL基线，未执行T101实服切断。18项离线通过不证明真实85/BE顺序、实际恢复/存档、新SQL serial、Chrome显示或Windows一致性。实际脚本会记录开始/结束源码及两份基线SHA256，购买前再次检查；真实顺序不满足边界时停止并保留失败，不虚构样本。后续必须root审阅、取得既定操作权及必要授权后自行执行。
