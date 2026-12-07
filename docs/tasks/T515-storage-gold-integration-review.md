# T515 仓库金币完整接线有限审查

2026-12-08；审查 HEAD `d51b63d4088e729347039fab51ffbaaf5c807aa1`。只读审查主库生产接线，复用 CONTRACTS 末尾、T509/T511/T512/T513 及 root 已通过的107项相关Python、4个JS套件结果；未重复大测试或默认套件。仅新增本文件和证据JSON，不修改代码、不commit、不接实服/API/SQL、不操作服务进程、缓存、凭据或原资料。所有包/界面观察均为离线合成，不是实际金币或保存证据。

## 结论与待修项

未发现新的后端经济接线阻断；发现一项 **P2 多标签快照恢复缺口 T515-R1**，阻碍声明该恢复场景已闭合。共享后端锁仍拒绝实际并发；未发现或声称资产损失。root 已收到具体位置与复现结果，修正和实服操作仍由root统一完成。

`web/storage-ui.js:47–53` 的 `sync()` 在历史数组找到本窗口 flight A 时只调用 `receipt(A)`，不会继续读取 canonical latest。若 A 已 confirmed，而同一快照 `storage_gold_operation` 是另一自有标签的新 B pending，A 恢复后 `operationFlight=null`，但 B 被跳过：界面 busy=false，存取按钮启用，仍显示 A 已确认。随后 B confirmed SSE 又在 `receipt()` 的 `79–80` 行因不同 request_id、非pending被忽略。这个场景不会自动重发，但用户看不到当前B且可能发出会被后端拒绝的下一操作。

极窄复现复用 `tests/js/test_storage_gold_ui.js` 的 fixture、实际 `StorageUI.sync/event`：本窗口提交A而漏终态 → 在snapshot history放入A confirmed与B pending、canonical设B → sync → B confirmed event。输出：

```json
{"case":"own terminal A history plus canonical B pending snapshot","displayed":"gold-1","status":"confirmed","busy":false,"deposit_disabled":false,"posts":1}
{"case":"later canonical B confirmed SSE","displayed":"gold-1","status":"confirmed"}
```

完整可直接复制命令、原样输出和审查文件SHA存于 [证据JSON](../evidence/t515-storage-gold-integration-review.json)。这是直接调用生产UI方法的合成恢复场景，未声称已在真实浏览器捕获该网络时序。建议仅修正历史恢复后与canonical最新未决收据的衔接：A完成flight后继续验证并接受当前B，保留epoch/session/generation、意图匹配、终态锁定和迟HTTP保护；新增这个单一场景，不扩大机制研究。

## 已核对的生产约束

- **旧purchase/item恢复**：`StorageGoldSession._recover_storage` 在无金币pending时立即super；purchase私有token继续由其本层封存并清token后进入item/base恢复。旧读取timer不能解除后来的金币或物品owner。T513中purchase timeout/full68组合回归准确保护原bug；本次静态未见重新截断。
- **BE/F80B与F805**：Standalone先将BE写入world，再调用两种经济observer；StorageSession两处delta集合均包含gold_update，先codec、state归约再经济hook。金币pending独占F8经济路由，额外拒绝竞争item/purchase owner；原模型在单域成功后拒绝锁定conflict，不退款。无金币意图仍委托原链。
- **revision与资产**：每次真实0B仅允许库金和revision增加一次；重复同值可以增加目录revision，但不能补BE。完整inventory/catalog/既有details冻结；生产宠物投影包括归属、origin、generation与装备而排除自然HP/MP，owner当前性仍重验。携带值变化必须有BE观察，非目标资产漂移触发恢复。
- **身份/重入/旧timer**：context绑定epoch/client/world/zone/entry_generation，迟发送、timer及恢复均核原operation。旧世界结果可以封存但不发布到新owner，不中止新连接；同角色prior_session仅历史，不同角色不继承。新68/08不补旧双证。生产68目前先安装真实inventory再同步封存旧意图；虽顺序与T513文字要求不同，静态未见中间await或由68补金币成功的路径，原integration用例覆盖unconfirmed与abort。
- **HTTP/UI保护**：业务HTTP只传输，SSE终态先到后迟HTTP不能盖回；flight、epoch和connection generation隔离仍在。confirmed金币回执要求双observed及transfer_possible；关闭、新会话及旧流保护保留。正常另一标签pending→terminal事件已覆盖，缺的是上面的history恢复与latest同时出现的组合。

## 验证边界及交付

本次只运行一段上述Node复现，未运行完整Python/JS/default套件。root提供的107项Python和4个JS套件通过被作为既有证据复用，不冒称由本审查独立重跑。审查不证明实服成功、拒绝、分域断线、正常重登保存或Windows原UI一致性；这些仍按T509由root唯一实服操作权完成，复用已可靠的地图/移动/保存证据。

T515没有独立worktree、临时任务分支或仅存var的必要产物；两个跟踪文档包含全部独有复现材料。交付后停止写入，不commit共享主库、不执行分支清理。里程碑时由root把本审查与修正验收结果一并归档，再按既定安全清理规则处理其它已完成任务树。

## T515-R1 修复后极窄复验

2026-12-08；修复集成 HEAD `68a3c95c3f137ec0911f2e2bc4d8bf08819b89a6`。完整保留上文 `d51b63d` 的原发现、影响及失败输出；本段更新当前结论，**T515-R1 的原始窄复现已通过**。

仅查看 `StorageUI.sync` 的修正处，并完全重跑证据JSON内原命令，未扩大测试：恢复A历史完成flight后，继续把canonical当前金币pending送入原 `receipt()`，沿用epoch/session/generation及终态保护。实际输出：

```json
{"case":"own terminal A history plus canonical B pending snapshot","displayed":"another-tab","status":"pending","busy":true,"deposit_disabled":true,"posts":1}
{"case":"later canonical B confirmed SSE","displayed":"another-tab","status":"confirmed"}
```

因此原先漏读B导致错误解除busy及漏显终态的问题，在此复现中已修复；POST仍只有A的一次，没有重发。文件SHA与输出追加在证据JSON `fix_verification`，未覆盖原finding。root另报告旧A HTTP/SSE隔离、B终态解锁的新增模拟以及4个JS套件通过，本次仅复用该结果而不重跑。

此结论仍只限离线合成UI复现，未接实服或真实浏览器，不替代root实际金币与恢复验收。只追加两指定文档，无生产代码修改、无commit；完成后停止写入。
