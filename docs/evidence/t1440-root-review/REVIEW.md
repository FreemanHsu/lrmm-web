# T1440 W1新增历史排除门有限复核

最终新增绑定未发现确定阻断。root已增加required八项subset，再逐项allSHA；其中包含metadata-preflight01.json及旧game/summon/native三lease，均在metadata读取与区间使用之前验证。初稿未强制这些key的观察记录保存在checks-before-required.json；最终13项静态/安全元数据检查通过。

安全元数据摘要为五次完整snapshot：866/arlen1707/057，其后868/1707120702/111、869/871/872均1707120702/057；对应entry epoch/map完全一致。区间offset922029085至end938744593，共16,715,508 bytes，小于16MiB。此次只核摘要字段与SHA形状，不重新读取该日志区间，也不把root逐snapshot身份审查计作本人原日志重放。

新增代码固定读取这个已pin区间并核SHA；随后最多读取1MiB+1判溢出，非空尾须完整换行，任何新增entry或snapshot立即拒绝。原区间被截短/改写会SHA不符，tail残行/坏JSON/超界失败关闭；不会静默忽略新entry。offset/end本身无额外运行时类型门，但已被required固定metadata全文件SHA绑定，本次实际值为合法真整数且有界，不存在任意调用者offset入口。

三实际lease仅安全status读取，均released：var/t1422-lease01.json、var/t1411-resume_pets02-lease.json、var/t1411-native01/lease.json；各SHA列checks.json。它们与最新学习/独审/保存/released组成八个强制pin，sources另包含PINS文件本身并展开全部路径。最终pins文件在本核验时尚未生成，属于root冻结/prepare执行前件，非实现失败；本报告不宣称其未来值已核。

prepare/execute沿wrapper attest调用predecessor，适于开始前排除历史中出现新slot0/未审entry。W1登录后自然产生自己的entry，退出审计必须按root所述使用base.attest，再核本次真实report/正常close与新状态；不应重新运行含旧offline/旧tail门的wrapper attest来验本次结束。这只是调用契约提醒，未执行任何入口。

界限：该摘要只排除已核本地网关区间中的slot0；不能证明原客户端或其它外部使用者不存在，root仍须fresh独占/guest/host核。未import外壳/attest/main、未读日志正文、无现场/网络/SQL/凭据/服务。只写var/t1440，未改公共源；完成停止。

最终wrapper SHA：`41bc753f4fe27bc309167b1638c99e022ef2ac22f9f99769b8e007d6a0117476`。原始有限检查脚本与两轮结果、源/产物指纹保留本目录。
