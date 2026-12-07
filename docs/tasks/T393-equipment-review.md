# T393 普通装备穿脱生产候选独立复核

2026-12-07，只读复核；结论：本次范围内未发现阻碍正常穿脱、旧会话隔离或资产真实性的具体缺陷。不是实服验收或存档证明。root可继续当前完整功能闭环，无须重开已完成研究或重复全量验证。

## 固定审阅对象

- HEAD：`052defb3a37da24fff75dd5c13ac7c1264f7cad7`，含T389。
- 未提交生产接线：`gateway/standalone.py`，Git blob `f83defca1aa48daa0e2858ad71b0acb2e61ee3d8`；其相对HEAD完整diff SHA256 `43d9969a97892c3e4fb82c99c23d6b2111d7dc23330419e498ce762f5c8e15ef`。
- `gateway/equipment_session.py` blob `3a25bdc23e2230fcaa570631adfef657ed89d802`；`gateway/equipment_intent.py` blob `7bb2216c31938ce8db4a70c00a945813932cfa34`。
- 去除临时MRO/packet wrapper后的 `tests/unit/test_equipment_operation_session.py` blob `b117c8992ad6b1488d4a80cfb50d719192ae0fe7`。
- 已读CONTRACTS最后T386/T388及T387段、T389/T390记录。审阅末再次核对HEAD及两个未提交代码blob，未变；其他并行文档、浏览器测试改动不在本次范围。

## 已核无问题与证据索引

- 写锁与归属：`equipment_session.py:48–63,239–312`，`client.py:30–45,389–393`。实际Connection.lock内先guard，再framing/write；guard重核client/world/zone/epoch/entry_generation/owner_context、ready及完整冻结前像，并重建pure的RX floor。旧HTTP、timer及迟drain不发布或abort新owner。旧同名角色收据仅prior_session历史，新entry清请求表。
- 普通资产边界：`equipment_session.py:105–127,202–231`，`equipment_intent.py:31–80,94–164`。仅可信内部profile，严格完整source及类型；保留非零option/synergy；穿上首候选空槽且block空，不交换；脱下满包零发送、目标由首空计算，当前等级/mask不阻断合法脱下。
- 权威与终态：pure以实际85后本人8A/8B和完整inventory前后像确证资产；68不是ACK，反序/expiry reason2/意外资产不成功。session需窗口中BC03，缺BC为unconfirmed且不由迟BC补票。超时/部分发送保留实际资产、恢复、不重发；完整权威结果优先于迟drain异常。
- BC/BD与连续性：`equipment_session.py:315–389`、`standalone.py:345–350,462–499`、`owner_pet_session.py:119–160`。玩家按真实BC/BD和本人外观重演，宠物以不可变生命周期浅副本重演实际BC/BD；允许合法属性变化，仍核完整身份/代际/资产/金币。owner容器更换或未观察变化不能冒充装备效果。
- 真实MRO/sharedidle：`standalone.py:45`、`equipment_session.py:80–96`与真实shop/sale/purchase、skill、pet、revive、reward、inventory gates。装备绕过仅自己的reservation，兄弟入口通过动态check_shop_purchase_idle阻断；既有双向门禁及API测试可复用。
- API/provider/snapshot：`standalone.py:90–93,157,835–836`及`equipment_session.py:239–264`。严格字段白名单，不能HTTP注入profile或脱下落点；生产provider/hero_mask确已接入。装备observer只在packet尾一处调用，未在owner宠物回调再调用；同seq还有session去重。

## 最小补充验证

未重跑root已经通过的95相关项或正在运行的默认全量。只以现有EquipmentSessionTests真实生产链夹具运行2项内存临时测试，0.026秒，均通过；没有修改测试或生产文件。

1. `test_packet_observed_once`：submit后仅用wrap spy记录真实observe_equipment，执行complete_equip；断言调用恰3次、opcode顺序85/BC/8A、confirmed且仅1次实际write。spy原样调用生产observer，不造结果。
2. `test_real_new_entry_revokes_old_receipt_and_timer`：submit后将既有transition-entry-fixture.json的完整entry_packets逐包送真实on_packet（包括新66）；断言ready恢复、epoch+1、pending为空、旧收据unconfirmed/prior_session、当前history空。再执行旧expire及_recover_equipment，断言无abort、无新增事件或write。未以手动reset替代生产新entry路径。

复现：`PYTHONPATH=tests/unit:gateway python3 -B -`，导入EquipmentSessionTests，临时继承并仅将上述两个方法加入TestSuite；使用其submit/complete_equip/receive/expire和asyncSetUp/asyncTearDown。新entry输入为`json.loads((_paths.ROOT/'tests/fixtures/transition-entry-fixture.json').read_text())['entry_packets']`，逐个`bytes.fromhex`传receive。无外部数据或var产物依赖。

## 未验证边界与交付

严重程度/具体缺陷/修复建议：无新增发现。不能由此宣称真实88/89成功、页面可玩、网络重连成功、完整宠物效果或退出存档耐久。上述仍由root唯一实服操作权完成；本复核没有访问18800、SQL、凭据、网络、运行中服务或cache，也未重新研究机器码/历史。

仅新增本记录，不提交；证据已在本文件及既有夹具/测试，不含独有var产物。交付后停止写入，由root统一验收、集成和里程碑清理。
