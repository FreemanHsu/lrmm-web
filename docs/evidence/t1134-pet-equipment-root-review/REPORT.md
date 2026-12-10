# T1134 · 公共穿装接线有限独审

结论：在以下源码指纹限定范围内，未发现新的阻塞项。此结论仅覆盖新公共分派、会话共享门及正常页面事件/共享门接线，不是整体验收、真实穿装或保存结论。没有改动任何主库/工作树文件，没有网络、网关、浏览器、SQL、服务或真实资产操作。

审核起点 HEAD ec499151，过程中 root 顺序集成 session/UI，末次 HEAD `05c00be712ba3ce79af405a9b5d3c7e6269219da`。公共实现文件读前/读后 SHA 均稳定；唯一所读文件漂移是 T1129 合同尾部追加根集成记录，原业务合同未改。原副本及当前差异保留于 source/ 和 source-check.json。T1131 工作树 session 与主库最终 session SHA 相同。

## 具体检查

1. Standalone 在每个将进行投影的包前冻结 world/owner_context 身份、copy.copy(owner_pets)、完整库存及金币；成功投影后仅同 world/context 调用模型观察，再做连续性检查。BC10..29 优先进入 owner pet reducer，4B/4C/4E/3D 同路；既有 active0..2 和 player3 路由保留。正常 85/4E/BC 不依赖重建67。非成功投影/无关被忽略包的早退未提供成功证据；转换/重新入图沿既有 context invalidate 封账。
2. 4B 为无身份的 connection-local 数字 notice；只有当前唯一 pending 可以由模型归属拒绝。4C/3D 使用 wire storage/slot 在当前 owner 生命周期投影，4E/BC 口袋地址没有从远端 entity ID 推造本人资产。远端8A/8B先按 actor 判定，pet observer收到完整未变库存；实际本人库存变化只能冲突。scope/owner判断仍属于已归属连接分派，不能把这些无请求编号的包宣称服务器唯一事务ACK。
3. `PetEquipmentSession.check_shop_purchase_idle` 经动态 MRO 覆盖其它正常经济/技能入口；同步 own token 只豁免同一 pet pending，自身guard结束即恢复。旧 Equipment 私有门的反向 override 明确拦 pet pending/uncertain。旧 sender 主链初始及最后guard都调用该门，未发现新pending可绕行点。已发送其它 owner 的预约会从反方向阻止 pet 准入。
4. LiveConnection 在严格当前 epoch 白名单和 ready 分派白名单均加入 pet_equipment_operation；原 generation/valid 判定保留。world-player 全量 sync、最终 event、phase 事件转发、pagehide/disconnect clear 都包含新组件；共享 actionPaints 采用既有重入保护。clear封闭当前world/预览；pending/unknown历史保留给新入图/收据封账，不把掉线当作成功。
5. 新 externalBusy 不调用包含自身的 shop.locked / inventoryTransfer.locked，而读 purchaseLocked/localBusy及其它组件自身预约；旧 Equipment UI 经已有聚合门可以看到 pet busy。仅对读到的当前getter链作有限检查，没有扩成所有未来功能的通用锁证明。

## 独立有限探针

`PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1134-pet-equipment-root-review/probe.py`：2项通过，原日志 probe-01.log。

- 实际生产 Standalone MRO/Connection 与真实 reducers：pending 后依次收到无关 FE、远端8B、另一口袋BC仍保持pending，随后真实模型的三包 synthetic 序列可confirmed，只有1帧4F。
- 真实 pending 时旧 equip_item 被宠穿装门拒绝、无额外帧；普通 shared gate也拒绝，同一pending的私有guard可通过且token不泄漏。方法名称含 movement，但没有调用移动API；这里只证明它所使用的共享门，不宣称移动实际发送测试。

`node /private/tmp/t1134-pet-equipment-root-review/probe.js`：有限断言通过，原日志 js-probe-02.log。使用冻结真实 JS 类原型和 root 函数，不构建DOM/浏览器；验证自身不递归、反向旧装备门、新旧预约/商店预约以及 SSE 旧epoch/未来epoch/旧stream/not-ready均不送达新收据。

保留原 harness 失败 js-probe-01.log 和 probe-01.js：用 Object.create 构造 InventoryTransferUI 时漏其构造器初始化 shared，导致读取 shared.inventory 的 TypeError；仅修临时探针加入 shared={} 后通过。没有修改产品代码，也没有将该失败改写为产品通过记录。未运行完整测试、现成129组、页面Chrome或任何真实流程。

## 主要源码指纹

- gateway/standalone.py：`9b019fc342f1c79c304e60705f86feded8aa50c46dc617aa6b6415506568bc85`
- gateway/pet_equipment_session.py：`a3ab0a5860cc9823270684f7395d2af8103b8d9b3b9f63f10ae449727ef94f9b`
- web/world-player.js：`3196e3372cc651bdb1e5c077c5d9626fe5dba1d90816621595a313bb3d09659f`
- web/live-connection.js：`e261a8f6f5cd9fc19353d69c9f8aeccda2d4e44ced6d245f54966cb9da69ceff`
- web/pet-equipment-ui.js：`3f4faafd50fa2861ace6eb117de8c930a4def7dc499993c150e7cb0aa2ff9015`

完整所读/探针相关清单为 read-manifest.json，产物指纹为 SHA256SUMS。有限独审完成即停，未触碰保留的 T1130 树。
