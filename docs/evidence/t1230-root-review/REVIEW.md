# T1230 有限封装独审

结论：两项已证清理阻断均已修复；最终同探针复验没有留下本次范围内阻断。仅离线检查，不是实服执行批准或部署实测。最终 root wrapper SHA256：`b035982c4d4d10ecce465aa0893a4aa239aa9f086ba374aa5bf99c4907235131`。

## 已复现及修复

1. 原 wrapper `synergy_upgrade_boundary(recovered)` 由 Base 完成认证 adopt 并清空 recovery 后，业务 raw/asset 门若失败，旧 ownership_anchor 仍指恢复前。以真实 auth_progress 合成 100→101 manager0→102 manager1、完整已观测关闭链复现，close 重入自动恢复核验后丢失原 closes，拒绝 `Missing actual original owned connection close`，零 logout。修复在 Base fresh/post_resync 成功返回后立即 anchor；包含 cleanup 代理。不会在认证前认领，不改变资产失败结果。
2. 显式恢复尚在旧 epoch reconnecting 时 flow 停止，原 close 没有只读等待而立即进入 Base.exact，拒绝 `Owned public/attempt/transport context changed`。修复只对已有 recovery 等待 latest_proof.accepted，40 秒上界，然后原 Base.close；没有第二次 resync。
3. 审计草稿整份 proof 含 raw.received_ms 浮点，strict_equal(p,p) 为 false。使用实际纯模型/实际 asset helper 构造收据，证明 receipt 自身严格相等、整 proof 严格比较失败而 json_equal 成功。root 将整 proof 两处改为已有有限 JSON 比较，body/receipt 继续 strict_equal；模块 m 在首次使用前初始化。没有放宽生产资产门。

## 有限复验

`probe.py` 只 AST 提取当前 build_session、原 Base.make_session/binding/configured_transport、原 auth_progress 与 json_equal，不运行任何 root 顶层脚本。底层页面、状态轮询与 logout 以明确内存替身实现，认证/adopt/close 实际方法不重写。raw 业务核验失败为有意注入，不能由该用例主张全资产已通过。

`probe-01.json` 保留两条原失败。该轮正常关闭对照还出现替身漏拦 Base.write 的 wrapper_sha256 KeyError，属于探针配置问题，不是产品结论；原脚本保存 probe-original-01.py。后续仅把模拟 write 绑定到对象，避免触碰真正发送，保留原文件不覆盖。

`probe-02.json` 与 `probe-03.json` 已读取相同 root 修复版，读取前后 SHA 全同：
- 已 accepted 的额外认证，紧接业务审核失败：仅模拟 logout 一次，正常关闭核验成立。
- 显式 pending 恢复停止：进行只读等待，待真实 auth_progress accepted 后仅模拟 logout 一次。wait 计数 2 含最终原 offline 等待。
- 已 accepted 显式恢复的原正常 close 对照：仅模拟 logout 一次。
- 实际模型完整 proof 的有限浮点比较正确；严格 body/receipt 比较保持。

## 接口与边界静态核对

以已集成 T1225 helper（6686522444873bbdd0845a4d90d3cba62f02fdb2dd4f49cc229f63982988906e）及 T1226 driver（1b80a14e112d87f0ada02048cfda0848752ee96f2ac1fa4fb87f1f044378117f）核对：unequip 无 pocket_slot，动态首空从真实 operation 取得；synergy 完整 source/target；equip 使用真实结果 expected_after.target；收据在 boundary 前写入报告；inventory_operation 在 world、equipment_operation 顶层；仅三笔有序经济动作后一次恢复。根 wrapper 的取消、UUID、计数、全 body 与原 guard source/dispatch 双检保持。

Base guard 的回滚字段不含 ownership_anchor，但此 wrapper 不在 prewrite/dispatch 更新 anchor；仅已独立认证或已完成 boundary 更新，故本次没有新增需 rollback 的 dispatch anchor。恢复中 cleanup 只认已核认证，不补业务、不移动、不重新恢复。新 entry 继续由完整原包和资产 helper 证明，不能仅凭 context adopt 断言资产成功。

preflight/deploy 只静态审了既有源、PID/start/cwd、旧 offline predecessor、端口/loopback、固定缓存和 HTTP SHA 的检查调用；没有执行这些检查、未接触进程或网络。主库当前文件与 startup/source_commit、实际运行进程关系仍需 root 执行其真实 attestation。源清单与底层 helper 实际接口未见本次正常一次链的新增阻断。

## 明确限制

不重跑默认回归；不执行 prepare/execute/deploy/audit 顶层，不登录、不查 SQL、不读取凭据、不发任何 HTTP 或游戏包。该探针不证明真实 1018 成功率、升降结果、实际加载进程、真实恢复成功或历史宠物生命持久化。原全局生命欠项不变。根审计对任何实际尾包仍可保守停止，不把尚未发生的正常关闭或全部资产核验写成实际成功。

本轮停止，不增加机制或派生实验。
