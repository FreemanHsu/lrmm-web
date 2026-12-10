# T1417 已确认active0的partial接续资产入口

完成有限纯模块，未修改原T1413/公共代码/旧实际文件，未进行实服/SQL/UI/网络。**原prepare_pets01保持failed，只有543袋0→active0确认；2035/2034未召唤、native未开始。**

## 最小调用

```python
# fresh已经由root独立鉴权/认领；rows从新entry首66之前起完整捕获。
proof = partial_assets.compare_partial_fresh(
    fresh, rows,
    intervals=[
        {'start': '2026-12-10T12:30:34.725786+00:00',
         'end': '2026-12-10T12:30:42.766003+00:00',
         'source': 'fixed actual862 completed online report'},
        {'start': clock_start['utc'], 'end': now['utc'],
         'source': 'actual new root login to fresh'},
    ],
    current_start=clock_start, current_fresh=now)
```

current_start/current_fresh严格只有utc/monotonic_ms两键，由root真实采样；UTC须显式+00:00，墙钟和mono非负且各≤180秒、两者差≤1秒，start.mono≤fresh.bridge_ms≤now.mono，now距该snapshot≤1秒。root须立即采now，不为过门回填/改时钟。返回只证明资产前件，不授权业务；root仍核released→新lease/offline863连续性、source/runtime、当前party与空锁、完整来源和两次一发预算。

返回reference固定原失败证据，comparison为完整资产比较，remaining_active_slots=[1,2]、replay_active0_permitted=False、vital_rollback_resolved=False。**不得重复召唤active0。** 原袋6/7是已审前像记录，实际动作仍逐次当前完整源验证。

## 复用范围和时间修正

compare_entries直接提取冻结T1413原函数，唯一roster扩展是keyword expected_active_slots默认(0,1,2)，仅另允许真int tuple(0,)；其它/重复/bool/list全部拒。完整before/after都必须是声明的active集合和八宠相同键；不删除宠、不改map、不合成生产67。

原三active默认仍原900秒墙钟/904在线量化门。**只partial(0,)**使用固定旧失败报告起止+当前真实≤180秒窗口，解除旧900墙钟门。旧实验已经结束，不能把修复等待离线当新实验预算；type2仍严格实际墙钟，type1只有两段已观察在线包络（旧8.040217秒量化10 + 当前最多181秒），新900秒总体执行权仍由root另管。保留真实862原68采样值与时刻2331532368.035041，不以root_failed_current缓存时间作为计时起点。原库存全部八字段、九timer身份/正值/单调/到期拒绝仍原compare_inventory；不会统一放宽时效。

完整current新66/八67/68/43/44/4A/46/空效果/原PetLifecycle由T1413 entry_proof核；root_failed_current862原lifecycle由实际before/confirmed/后续read逐步重放。selected543新67只能保留原current非生命字段、装备及限定三3709时效，HP/MP观察差异逐值保留且债务不关闭；七非源宠完整decoded和原120B保护（跨entry仅96..99既有局部字段例外）。owner除新entity仍全字段严格，GP/XP/budget/cell/SP/skills/quests/44、六201等不得改变。没有把原新的stationary seed deadline=None当移动ACK，也不替root的具体motion窄修作判定。

## 实际绑定与原证

- report SHA `0ef626a5f59a58b40d184649debe70509381fdcaa753ccf3f6670109ecbcb55d`
- raw SHA `ff54cf1a6163791b7ec15660455c9a77a874b9d314b1521e3abc250511b3dea3`
- root partial audit SHA `f9d4d35c2a2cdc709ae11c3b49d32b6477053fb9776cd083e11b1c90c271b00b`
- released lease SHA `0bff6ead07ed0117546a73ff73a53e193fa7db2b71ce49a7ccaedd4a95182c24`
- archived execution tar SHA `4fa76a16f8e1f415fdab842a2ea57f2ab780630f787099b119a1a2636a60dfc9`

load_reference每次固定核上述归档/原件及source-map SHA，570原source成员路径/regular/大小界/逐SHA全核。只使用归档原source，不要求现live wrapper永不修改；真正用到的原T1413函数另pin完整SHA。31原包，4POST全200，实际唯一summon0的positive_lifecycle proof与存储proof逐字段同，root_failed_current后raw尾为空；完整normal863/close862，audit/release均同report/raw/remaining2/nativefalse。reference-audit.json保存该复核，不把它改成原全流程通过。

## 离线检查与限制

check01/02原8组都通过；check03最终10组通过。新增fresh均为明确synthetic，使用实际862前像和生产PetLifecycle/原entry parser重新构造测试包；并非新登录。覆盖partial正例/9timer、原三active默认拒单active、错误模式、SHA错误、active0移除/额外召唤/重放计数、真实新67 XP/92/装备变更拒、96局部例外、owner经济预算位置/旧201/非源MP拒、缺68、时间越界、输入不变。

第一次冻结fc2e853d…仍继承旧900墙钟门；root指出失败闭合后修复等待不应计入新实验。原冻结文件/构建/测试及日志均保留`.before-long-offline`。long-offline-before-after.json以同一合成fresh证明旧门原失败与新门通过；另测长离线type2减1001可以在真实墙钟内、type1装备减1001仍按仅两在线区间拒绝。当前UTC/mono真类型、≤180秒、差值、fresh绑定、原第一段逐字固定均有反例。未扩大观察器/协议/动作或原存档结论。

最终module SHA `f944585e57f9113b18e4a3168804d4d7f0e0d6bafa9b06b963fe92efeae85071`。build.py可按固定T1413重新生成同字节模块；finish_module.py仅保留前轮构建历史，不作为最终生成入口。SHA256.json覆盖全部交付，完成停止。
