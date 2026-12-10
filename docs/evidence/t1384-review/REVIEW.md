# T1384 — 807 首次采购后的有限失败独审

结论：确定的新 helper 计数缺口；原报告继续为 `failed`。本次唯一采购已有真实原 85/BE 双证，但没有归档的公开购买后完整快照/收据，不能将本独审当整条染色验收，更不能再次购买。

## 原件与执行边界

- `var/t1377-dye807-actual01/report.json` SHA256 `abc0c97a08c9196bda44a638be6459b03f34d4ea001c9a4e4946fe57c70c3517`。
- `packets.ndjson` SHA256 `ee6fc18d53655eae7acfdb09eb373ebd12b91fb5ecd500c202724a4ea475dae4`，109 行。
- 执行提交 `0987d8d7e151f0cfb56619c1be8945625cae71c6`；独审逐 SHA 核对 12 个直接相关执行源，见 `evidence.json`。报告的全源稳定声明保留，本轮没有机械重验全闭包。
- 16 请求均 HTTP 200：login/select、9 move、NPC open/select、shop open/buy、logout。没有第二 buy、shop close、dye 或 resync。
- 原失败为 `AssertionError: Exactly one transaction write required`；没有 browser errors。最后完整在线快照 `dye807_before_buy` 为 epoch853，金币7982824、颜色8569。
- 终态为 offline854，world=null，`last_close={epoch:852,complete:true,roles:[login,manager,zone]}`；normal_close_verified、ended_offline、source_hashes_stable 均 true。852 为本次认证连接尝试，普通 B0 将公共 epoch推进到853，没有额外认证恢复；last_close852 不应误判为漏关853。

## 确定的计数错误与最小修正

`gateway/client.py:19,388` 的既有30秒心跳调用 `zone.send(b'')`。`Connection.send` 在 write/drain 后追踪 `payload[0] if payload else None,len(payload)`，故 send:None 是空负载发送的计数，不是未知业务 opcode。`Standalone.trace` 总是计数，但 zone protocol 日志仅输出特定 opcode，**不输出 None**；因此没有可独立给出的心跳精确时间或一行 protocol 日志。这里的实际证据是发送追踪计数，加已核执行源的严格映射，不能伪造原 TX 字节记录。

购买前至终态发送差额只有 `zone:send:157=1` 和 `zone:send:None=1`。`tests/browser/dye807_assets.py:115–118` 把后者计入“恰好一笔交易”；`observe` 的 source/state 两端 send 字典（约280–288行）同样未过滤。这是确定的两层缺口。

复用了现有真实模型 synthetic fixture，未制造 actual after：

1. 原正常购买 fixture 原函数可过；仅增加空心跳计数即原样复现本次错误。
2. 已完成购买/染色证明的 fixture，仅增加空心跳计数又被 observe 总账本拒绝。
3. 现有 `test_pet_heal_live.writes` 精确排除 `zone:send:None`；额外真实 opcode222 仍保留，不能借修复隐藏非授权写。

最小建议：复用现有 `writes()`，或完全等价的唯一空心跳过滤，在 receipt 两端和 observe 两端统一使用；真实 opcode、请求次数、单笔原85/BE/FC及完整资产门均不变。现 `test_equipment_enchant_live.one_command` 已复用该函数，**不需要为了本错误修改 flow 的业务一次性门**。本轮未修改任何实现。

## 已证购买事实

实际最后两行且购买前快照之后的全部捕获原包是：

- epoch853 / 2326090541.063833 ms：`850d01270301000000000000000000`。
- epoch853 / 2326090542.779375 ms：`be84ce7900`。

独立读取完整实际9C并与购买前目录对照：商人66、目录槽1、807、tax100、报价100。实际请求 quantity1/total100。原85解析为首空袋13完整记录 `{slot:13,item:807,count:1,option:0,option_level:0,duration:0,synergy:0,synergy_level:0}`。原BE余额7982724，较前像减少100。

使用已核 SHA 的生产 `OrdinaryPurchase`，从真实购买前完整 pocket/GP 重放这两包，所得模型为 confirmed。此结果是**本次独审派生的模型证明**；局部观察序号1/2不是服务器原 RX 序号，也不是报告中已保存的公开收据。完整结果保存在 evidence.json，明确 `derived_model_public_is_archived_public_after=false`。

## 缺证为何发生及接续前件

flow 在 wait 返回后先调用 purchase_proof，成功才赋 proof/记录 `dye807_purchased`。该 proof 在本次出错的位置之前确实已执行 public/model、完整pocket、GP与业务原包比较；但该临时 after 没有归档，静态调用链不能替代可独立重放的公开原件。

root 的 `snapshot('root_failed_current')` 又先调用 asset_gate，仍使用同一 purchase_proof，异常被异常处理中的保护分支吞下，所以报告未增加失败在线快照。此解释来自已核源与字段缺失，报告没有该二次异常的独立栈，不虚构栈证据。

报告无 `root_purchase_proof`/`dye807_purchase`，终态world=null，故本轮**不声称**已保存 public confirmed after、购买后完整六宠/任务技能/全资产或染色/显示/刷新/恢复验收。原尾部没有FC/第二85/第二BE等额外捕获经济包；这仅是捕获范围的有限事实。

root若另行授权接续，应以已审旧完整前像加本次真实唯一85/BE为购买映射，在新fresh完整entry核对袋13普通807、GP7982724、颜色8569及其余受保护资产；仍需正常拥有权、当前来源和菜单重新绑定。不能把本文件当自动执行许可、伪造 after 或重买依据。全局活动宠生命持久化欠项不关闭。

## 可复现与范围

`python3 -B var/t1384/audit.py` 只读原件/纯模型和已有合成fixture；只写本目录 evidence.json。`audit-01.log` 为首次有限检查原件，`audit-02.log` 是移除脚本无效占位断言后的相同有限复核。两者均保留，未覆盖原 actual failed。

本轮无网络、浏览器、SQL、账号、服务、凭据、Git操作；未导入 root/live main，未读认证内容。不将 T1383 的未来完整成功审计入口放宽到接受此 failed。没有等待或开启后续业务。
