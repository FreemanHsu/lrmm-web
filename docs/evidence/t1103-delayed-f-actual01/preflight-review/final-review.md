# T1105 有限根封装独立审查

结论：当前固定源码的有限只读/纯内存审查未留阻断项。此次未运行部署、prepare、浏览器、HTTP、游戏、SQL 或服务检查；这不代替实际 F4376 药效、买入、恢复与正常关闭原包验收。

## 发送、资产与恢复

- 按 T1103 合同核现 root / 已集成 flow 接口及旧 OwnedSession 继承链。普通 move 不带客户端 UUID，buy/open/use 仍采用新 UUID；真实动作上限为 12 move、1 buy 且 <=500GP、1 use、1 resync。第 13 move 合成拒绝。
- 原 fresh 对比仅 decoded，能漏 byte100 原文变化；修后全六宠 120B、hash、当前 origin 与 roster 核验，只放行既有跨 entry 96..99。保留原反例；byte100 拒绝，96 正例通过。
- 原 Base.close 首次接管 own context 后误用业务资产门，可被历史 GP 差异挡住正常 logout。修后 cleanup fresh/post_resync 仅原身份/鉴权接管；同一反例恰好一次 logout。业务 fresh 失败后另行 close 的正例仍通过。
- after_buy 在 root asset_gate 前采用真实 confirmed proof 的 bought/spent/item，早到响应已投影的状态不会被当成未经授权资产漂移。after_use 同理先置 consumed 再比较；flow receipt 包/字段核验仍在对应 boundary 前，root 的 resync 再要求当前 receipt 严格等于该 proof，request_id 等于唯一 use 请求。
- 原继承 guard 实测：continue 前 intent 拒绝时 recovery/stage 回滚、零 resync 记录；进入 continue 后抛异常保留 recovery/stage 与唯一 may-send 请求；正常 continue 同样仅一次。不能将不确定发送降为未发再试。
- recovery 使用旧 auth_progress、完整 owned binding 与原 close 链；新 flow recovered hook 先通过 root 接管再做业务资产核验。源码漂移等业务异常不能取消既有自有会话的清理责任。

## 部署、租约与清理

- deployment 分开验证已加载 T1091 backend commit/205 源与当前 static HEAD，生成缓存走原 assets 的 SHA/bytes，tracked static 走 git show+磁盘+HTTP。沿用 loading.local 的原 PID/启动身份/离线检查；此次只静态审查，没有复做这些实机检查。
- 新根 main 明确绑定 runtime/lease/source/script SHA、角色 slot2、固定预算、offline predecessor。补充修复已实测：gateway_pid 必须真 int 且等于 runtime；issued 必须等于 attested、UTC 零偏移、expires-issued 精确 600 秒、签发距当前不足 120 秒且未过期。
- 正常 600 秒合成材料通过全部 main 前检，探针在输出 mkdir 前主动停止。错误 PID、布尔 PID、issued 不匹配、一天 expiry 全部拒绝；没有创建实际 runtime/lease/output 或浏览器。
- 业务异常保留 failed，由 Base.close 只做已证 own selection/entry/recovery 的正常退出。未能证明 owned close 则 root_action_required，不重放业务。
- 有限诊断限制：尾包归档的 32MiB/完整行检查失败时，内层后续 source_hashes_stable 不会写出；normalclose/root_action_required 已先保存，browser.close 在 finally。该情形需 root 离线补审，不能据缺失字段宣称源码稳定或整体成功。

## 原失败、证据与边界

probe-01.json 保留 fresh raw 与首次 cleanup 失败；probe-02.json 保留中间修后结果。boundaries-01.json 的两个 main 案例被探针错误的 bytes HEAD mock 提前挡住，不能作为租约结论；已改 str mock，以 boundaries-02.json 为准。probe-03.json 的 7 例与 boundaries-02.json 的 8 例均符合预期，使用已集成主库 flow。没有机械重跑已有回归。

产物：probe03.py、boundaries02.py、对应 JSON、最终源码副本与 final-audit.json。真实购买报价/延迟到期/唯一 F 的原85及BD结果/硬刷新零 POST/完整恢复/尾包与 offline close，仍由 root 在新鲜有限执行原证中验收；离线结论不保证这些实服结果。

固定 SHA256：
- `var/t1103_root_runner.py`: `f29eb6309155d9b09423895a3f77b6b3519f903835ab95793c712aef61895175`
- `var/t1103_deployment.py`: `b7bdefc9de6fe9bc7ea6db6e36828f59f76d9d449f29ceddb88b0e22f9cc1743`
- `tests/browser/quickbar_member_item_flow.py`: `b5ecef0ddf568010b9a505374863fa826e1ae2e8127765ac26eb3ffb71e12331`
- `var/t1060_root_runner_before_t1068.py`: `185eb1d1ad275badf48b4c3fd3c5490ed9168ac75d4b656a53dae95bcd7d589b`
- `tests/browser/live_owned_session.py`: `3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd`
