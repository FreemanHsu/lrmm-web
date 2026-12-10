# T1388 prepared 根外壳有限独审

结论：所报旧关闭连续性缺口已补；在本轮静态/纯函数范围内未见待修的确定阻塞。仍须 root 对冻结后的 `prepared=True` helper、`run807_prepared` flow 做最终实际接口组合；本轮没有导入/运行外壳、prepare、attest、浏览器或服务，不宣称实服已过。

## 确定缺口与修后证据

原稿 SHA `997ddc1bb2b364be31b80677204909bfd0e0b07c5669c0175b70270bbfec7631` 仅在 execute 比较新 runtime 的 offline，prepare 可以接受与旧失败854无关的另一个offline。原稿由 root 保存为 `root-before-offline-binding.py`。我方落盘 `wrapper-read01.py` 时 root 已完成修复，因此该副本是修后版本，不能称原稿。初次附录检查错误地假定两份备份应同 SHA，已拒绝并保留 `check-after.log`；更正检查来源后仅重跑同组窄检查。

修后仅增加 predecessor_offline 及 prepare/execute 两个 attest 后的调用：固定旧pins、released/reportSHA/正常关闭，再严格绑定旧terminal的mode/phase/epoch/entry_generation/retry/world/pending/transport/ready/connected/latest，以及明确854、完整close852三连接角色。原terminal纯函数正例可过；新epoch/retry/entry_generation/错误close/connected与错pin均拒绝。最终SHA `a87947954beffe25d2a444f8a23eb1f77e9d6bb9dc9dd7e608a3e1021518d769`，见 `checks-after.json`。其他已审 prior_fresh/build_session/sources 的 AST 与原稿相同。

## 已核边界

- CAPS只有login/select/cancel/logout、唯一染色、一次resync；300秒lease，零移动/切图/NPC/shop/buy。两层实际dispatch检查保留，不依赖flow口头限制。
- 固定旧failed报告/raw/T1384独审/根审/released引用；重新用实际85/BE和OrdinaryPurchase推导袋13、GP7982724，只称派生映射，不伪造丢失public after。
- fresh比较完整stable_assets、完整14stats/budget、44、实际last75 target、六宠全raw（只packet-local96..99例外）。真实已pin原件加显式synthetic fresh正例通过；GP、源aux、额外袋项、MP、44、错误位置、宠92字节变化拒绝；96字节例外按已有合同。新fresh的原66/67/68完整性仍须真实helper检查，这些纯函数例不能替代新entry。
- fresh和recovered先父层认证adopt，再anchor，随后资产检查；资产失败仍已持有明确清理归属。自动恢复只走父层cleanup_only；显式恢复只等原accepted证明，不再resync。close使用现LearningOwned的window.worldPreview，未调用历史裸global路径。
- 新dye_before在进入真正continue_前abort会回滚；进入continue_后即使异常也保留may-send前像。AST提取的真实guard三种窄probe通过。父Base负责recovery/resync_stages/closing等已有字段，未被新层替换。
- snapshot先调用OwnedSession保存完整候选，后exact/asset_gate；boundary也先保存原state/request_count。记录不是accepted，不因失败留证继续授权。
- 业务完整八字段、固定源13/807/普通/数量1/旧色8569/GP、当前epoch、canonical UUID、唯一请求计数及实际染色proof先完成再恢复；未知拒绝且不重发。
- 部署仍复用已审loading.local：当前加载source/manifest/cache/http、PID起始时间/cwd/loopback监听/无人使用/offline只由root实际核；本轮仅静态确认调用及绑定，不调用该函数。执行代码/lease/runtime/head/expiry、UTC及预算均再核。

## 限制与原失败

T1377原报告SHA `abc0c97a08c9196bda44a638be6459b03f34d4ea001c9a4e4946fe57c70c3517` 及 failed 保持。现有807不得重购。T1384已证空心跳误计数仍须由并行helper的冻结修正处理；本外壳不抹除未知opcode、不补造原after。全局宠物生命持久化欠项不关闭。

检查共12项前像/guard有限结果和7项修后offline门结果；只执行AST提取纯函数与显式小替身，未声称验证完整继承栈运行。实际新请求、完整raw、新entry、UI显示、恢复和正常关闭仍由root真实执行/后审承担。审查结束停止，不继续扩边界。
