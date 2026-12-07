# T537 仓库宠物存入单证恢复独立审查

2026-12-08；实际源提交 `5dbab574181f07916b2d84d46945868c1c54f69d`。本任务仅离线阅读并新增本文及 `docs/evidence/t537-storage-pet-recovery-review.json`，由 root 提交。未修改生产、原报告或 Git，未运行网络、游戏、SQL、浏览器、registry、配置加载或进程操作。源码清单文件只做 SHA256/Git 字节比对，不加载配置或凭据。

## 结论

接受 T535 这一次真实存入的“生产目的单证后切断 → 唯一自动重入 → 当前状态恢复”有限验收，没有发现阻断。新 UUID 为 `229c2845-c4ff-4129-833d-1eda82d91a66`，目标口袋 5 已在新会话显示为仓库 0；旧请求仍是缺源证据的 `unconfirmed/prior_session`，不能把恢复状态解释为旧请求双证 confirmed。

## 原始证据与来源

逐字节核对 `var/t535-pet-deposit-recovery-01/` 三文件 SHA256，并确认独立 cut 与 report 内 cut 相等：

| 文件 | SHA256 |
| --- | --- |
| report.json | `21d0199830dda0184a4fa75ca51107055efa2bf20b8505a2b546a88c44cc54a9` |
| cut.json | `887d4e2f38ae887a9cb0e742346bd58e3ec6d7e10d4a2c1010ed7b4806d95cf6` |
| events.ndjson | `5003560d52e96cc8cbfe57eab805fb8e7f129b70f67b21a2c16c8e63d8008a6c` |

report 前后提交均为上述实际提交；前后 136 项源码/固定证据清单完全相等。逐项重算当前文件 SHA256，并以只读 `git show <实际提交>:<路径>` 的字节重算 SHA256，136 项全匹配。另核四份 prior evidence SHA；没有导入或执行完整探针。report 的运行来源、root lease、stopped gateway 是探针记录/操作者陈述，不是本离线审查新取得的进程证据。root 提供的命令退出 0 未在三文件中另有 shell exit artifact，因此不冒充独立复核退出码。

## 切点与收据

阅读实际 `Probe.on_packet`、生产 `StandaloneBridge.on_packet`、StorageSession 归约和 client 收包循环：探针先 await 生产处理，再核对原 packet、实际状态及收据，保存 cut，归属检查后 abort 自有 zone 并抛 `ConnectionResetError`；client 的 `await on_packet` 异常阻止继续分派下一帧。既有离线同 buffer91 测试仅作为实现旁证，本任务不重跑或把合成帧当实服证据。

实际 epoch140/entry_generation4，F80701 外槽 0、内 record 地址 1/5，完整 120B 与当次源原文相等。接收序号 19、处理前序号与写屏障均 18。切点收据 pending、destination=true、source=false；warehouse revision1→2、complete=false、invalid_reason=pet_update，目录仍为空的旧目录，未伪造目标摘要。切点完整公开资产与初入/发送前逐字段相等，源宠物仍在口袋。

33 条 events 中宠物收据事件依次为 id72 pending/无证、id73 pending/目的单证、id76 unconfirmed/目的单证、id118 新 epoch 展示旧 unconfirmed/prior_session；始终 source=false。4 条 observed_packets 均为 F8，没有分派91。此结论不表示91未被服务器发送、未到 socket 或未在加密缓冲区；切点只证明生产 F80701 应用后、下一帧分派前。

## 新会话、资产和操作预算

对报告原始 66/67/68 使用纯解析器重算并逐字段核公开状态：140 是 66/六67/68（序号1、3..9）；141 是新66/五67/68（序号20、22..27），entry_generation4→8，完整屏障与 online/ready 一致。两次同角色 slot2 选择分别显式/自动，唯一 retry0→1；旧140 login/manager/zone complete close 已记录。

原始 F809 重新解析后与两次完整目录相等：140 空库，141 只有库槽0；第二次详情原始 F8070800 位于 seq37，内 storage2/0，完整解码与缓存相等，已证明的摘要字段吻合。raw53/raw54 不推断对应完整 record 字段。源→详情 120B 仅偏移0、1改变（1/5→2/0），其余118字节严格相同，连 T530 容许变化的96..99本次也没有变化。

另对 T531 最后 open 前像重算六宠差异：五只非目标原文完全相等，目标仅96字节40→0，符合已裁决的 T530，未改旧 failed 报告。余五宠在本次140→141的完整公开行、120B、SHA 均严格相等；背包/装备、金币、技能/SP、任务、角色公开资产均相等。本次实际跨 epoch 的这些资产无需 entity_id/自然 MP 排除也相等；沿既有规则保留这两类允许变化的比较边界。原两角色完整列表行在全部阶段保持。新141从恢复68、目录详情完成、迟timer等待到正常关闭前的完整资产相等。

预算为 F7 open2/deposit1/pet_detail1，写计数与完成发送计数一致；应用 Zone 69两次、F7四次，唯一经济发送 epoch140，新 UUID 不等于四个旧 UUID，无其它经济或移动重发。正常认证握手不计作应用动作。详情完成到 late_timers_inert 的实际时间差 `3229.759290933609ms`，packet_counts、storage_session 和旧收据不变；新当前 operations 始终空。正常 close141 的 login/manager/zone complete，最终 offline142/retry1、world=null、ready/connected=false、zone_connections0；正常登出清旧历史，没有以清历史倒填成功。

## 复核方法与未验证边界

仅执行短 Python 标准库断言、纯 entry/gameplay/storage/storage_pet 解析与只读 Git 字节校验；未重跑 T535 的32项或默认全套。第一次目录断言因 codec 还包含 `action:9` 外层键而停止，核清后比较剥离 action/kind 的目录对象通过；这是审查脚本预期修正，不是生产或证据缺陷。机器结果保留原文、序号、hash、计数和具体判定，可按上述固定输入重算，不依赖 report.status 单独下结论。

本次不证明浏览器真实操作/视觉、全部宠物类型、新拒绝样本、取出恢复、任意竞态、服务器崩溃原子性或数据库持久化。T534 SQL 是此前六口袋/空库基线，不能当此次存入后的 SQL/永久 serial 证明。3.2秒观察与已有离线旧timer覆盖只支持已执行的有限路径。存入目标留库0，不发补偿取回，不扩大原版研究。

## 交付与里程碑清理

本审查完成后停工，由 root 验收和提交两新文件。必须先归档上述原 report/cut/events 及必要复现材料，不能只留 var 或只保存本摘要；本任务没有独立子工作树或分支。root 在里程碑边界核对停止使用、成果已集成（cherry-pick 核补丁等价或实际集成记录）、无未提交/独有未保存成果后再清理合格旧任务树和临时分支，保留活跃、待验/未集、用户、main 和主集成分支，不改 main 推进方式、不推送、不重写历史。
