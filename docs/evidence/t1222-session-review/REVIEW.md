# T1222 1018 会话接线有限独审

结论：在下列冻结 SHA 范围内，没有剩余已证阻塞。旧稿的移动 ACK 后仍运动放行问题已复现并修复；另一个迟交叉 kind C4 的静态担忧经真实分派器检查未复现，不能称为第二个生产缺陷。当前仅 3 个指定内存用例通过，不替代 root 整体验证，不代表真实 1018 施用或保存已验证。

## 范围与源

主库 HEAD c0b948a10c99bea7ff377640a2ed941b8b95bb50；公共接线仍为未提交工作区。完整执行前后 SHA 在 session-probe02.json，稳定一致：

- gateway/synergy_upgrade_session.py: 9970c5a2a8dbffac833e00daa2096b058bebd732c49ecf73a46d1f766e0880ba
- gateway/standalone.py: 745a0f882bf395c27b7d82a7a2edd9822ea27318ae0a61ab815d54688128047c
- gateway/inventory_history.py: 6fc1044b75693ffdef67cfda705330f9fece32916f0e7006b629a018ed46ea08
- gateway/synergy_upgrade.py: aa9954315e1d948dae459e59ab061aa20abf168a49fcaf6835768bb62a9947b9

只写 var/t1222；没有公共实现修改、网络、HTTP、SQL、凭据读取、浏览器、真实业务、服务控制或默认全套。所有包与传输是既有合成 fixture。根的配置查询和实际权限不在本次验证内。

## F1 已复现并修复：移动 ACK 后静止门

旧 _synergy_idle 仅凭 pending 为空，实际移动 ACK 会先清 pending，而 cell 与 target 尚可不同。原静态函数复现保留在 static-probe01.json / draft01。真实 Standalone 的 request-lock / actual-writer 用例在 walking_after_ack 分支复现旧稿返回 pending、未拒绝派发；见 original-session02.log。

当前重用 motion_proof、non-tainted、position_valid、cell 真整数形状及 cell==target，同一 _synergy_idle 在请求准入及最终写前重核。当前用例同时检查排队请求 epoch 变化及写前 source、非目标槽、死亡、移动、shop、owner/entity/name/entry/epoch/client/zone/world 变化；均通过，未绕过自身 reservation。

## F2 更正：迟交叉 C4 的实际上下文已失效

原静态审看到 cross-kind 分支无 pending 条件且 finish_inventory 可以用参数覆盖 public status，因此曾报告潜在 conflict→unconfirmed。实际 source85 提前到达产生 conflict 后，同步 reconcile_inventory→set_phase('reconnecting') 会先增加 entry_generation 并清 owner_pet_context。迟 kind0 即使走旧 cross-kind 条件，synergy_current 也已为 false。因此原稿实际用例保持 conflict，未复现降级。不能把静态路径当成实际生产可达问题。

root 当前在两个方向明确追加 pending 条件，是防御加强。当前新 synergy 迟 kind0、旧 EquipmentEnchant 迟 kind2 两个真实分派器用例均保持 public 和历史 conflict；原始观察、原稿、首次误期望造成的脚本断言失败均保留，不覆盖历史。

## 其余定向静态审查

- request_lock 内完成严格六字段/ID 去重/共享 256 容量/当前 pending 准入；旧请求同完整 body 返缓存，不重发，历史 receipt ID 拒新提交。完整 source/target 真类型先于缓存比较。
- submit_economic 捕获 world、owner context、entity/name、entry、epoch、client/zone；Client.send_guarded 继续绑定 zone；Connection.send 在自身 lock 内同步调用 guard，之后无 await 直到 write。synergy_writable 再验完整背包前像及共享门。当前有限探针使用合成 send_guarded 延迟，不声称真实 socket 写入测试。
- shared check_skill_idle / check_shop_idle 的 MRO 遍历没有看到回到 _synergy_idle 的自递归。新操作自身 inventory_intent 由外层精确身份门保护，最终 idle 不因自身预约必然失败；正常请求用例已实际走通。
- C4 kind2 用纯 synergy_result，kind0 用原 enchant_result；unsupported/malformed 在解析失败处分流，当前 pending 进入 unconfirmed/recovery，不作为成功证据。新操作写前或旧 owner context 的包不能供 C4 收据；valid cross-kind 只处理已写 pending。
- 85 仍单一 inventory_delta 完整解析→投影→observe_inventory；新类型纳入写前忽略、RX floor、owner context、严格完整 pocket 模型。旁路商店/仓库观察保留。新 68 作为 full snapshot 只 unconfirmed，不能补 C4/85；entry/phase 变化封账并使旧异步 guard/timeout 失效。
- InventoryHistory 仅扩展类型集合，保持首次不明终态封存、name+slot 所有权、prior epoch 恢复和异角色清除；未增加重发能力。确认与拒绝后释放 intent，不把恢复快照作旧 ACK。

## 有限检查与原失败

命令：`PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1222/session_probe.py`

最终退出 0。旧稿 2 个用例中恰 1 个预期失败（运动门），另 1 个通过（交叉 C4 担忧未复现）；当前 3 个指定用例全过。runner 只在内存中替换 draft01 中两个真实函数以复现原稿，使用当前真实模型，不写原实现。

session_probe_initial.py / session-probe01.json / original-session01.log / current-session01.log 保留首轮：其自身曾错误要求“两项旧稿均失败”，因此末尾断言退出 1；测试实际结果是旧稿 1 失败、当前 3 通过。第二轮仅修正这一研究预期与输出文件名，未改产品。最终日志为 original-session02.log / current-session02.log，完整结果 session-probe02.json。

边界：未重跑模型矩阵、默认测试、真实随机分支、实际网络时序、恢复登录、SQL 或 Windows；本报告只是本次有限接线审查。后续源漂移需 root 根据修改范围重新判断。
