# T847 · 固定延迟药候选与纯时间门禁

状态：**纯模块交付，待 root 验收/集成**。共同基线 b265ffee，隔离分支 `codex/t847-delayed-consumable-model`。不开放生产接口，不声明56项当前配置或实服使用通过。

## 实现与归属

仅新增以下五个文件：

- `gateway/delayed_consumable_profiles.py`
- `gateway/consumable_delay.py`
- `tests/unit/test_delayed_consumable_profiles.py`
- `tests/unit/test_consumable_delay.py`
- 本任务记录

候选来源是已归档 `docs/evidence/t846-delayed-source/delayed-consumables-source.json`，SHA256 `25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79`。已读 CURRENT、CONTRACTS 的 T847–T849 约定、T846任务/来源及既有两个消耗品模块。生成时从固定来源提取56个静态元组；生产模块运行时没有文档、原资源或配置读取。单元测试读取已固定哈希的归档作为独立期望值。

`delayed_consumable_profile(item)` 返回独立候选副本；未知值或非严格整数返回 None。`delayed_consumable_profiles()` 按ID排序返回56份独立副本：35 HP、21 MP，delay105..966。独立 profile_id 为 `ordinary-character-stat-delayed-v1`，字段对应旧profile；固定 configuration/effect/name/delay 全部保留。所有 `current_server_row_verified` 和 `live_use_verified` 均为 false。4373实际HP600；8659/8660/8661实际HP1080/1320/1560。没有按名称/相邻编号推断。旧10项profile及其接口未改。

root明确负责当前配置的完整56项/整个effect集合比较及可信provider；本模块不重复增加配置分类器，也不以候选名单批准使用或购买。

## 时间门禁接口

`ConsumableDelayGate(clock_ms=None)` 默认取 `time.monotonic_ns() // 1_000_000`，测试可注入非负有限整数/浮点毫秒函数。所有公开调用每次只取一次时间；坏时钟、NaN/无限值或相对此前观测的时间回退抛 ValueError，且不清除既有记录。内部 Fraction 保存输入的精确数值，防止极大有限浮点值加小delay时丢失等待；公开输出仍是整数。

- `allows(item)`：该ID尚无有效记录，且有效ID总数小于20才返回 true；不预留。
- `remaining_ms(item)`：该ID自己的剩余整数毫秒，未登记为0；与全表容量等待分开。
- `record(item, delay_ms)`：item为1..65535严格整数，delay为0..966严格整数。新ID占一格；表满拒绝新ID。已有同ID只保留或延长有效时间，不增加格数、不缩短等待。
- `snapshot()`：独立JSON形状 `{remaining_ms: {"物品ID": 整数}, capacity_remaining_ms: 整数}`。满20项时capacity取最早释放的剩余值，否则0；不含epoch/owner/startup字段。

到期条件严格 `elapsed > delay`，相等仍阻止。每项剩余为 `max(0, floor(delay - elapsed) + 1)`，因此delay966初始最多967。相同ID跨背包槽共用时间；不同ID不按HP/MP属性互锁。注入时钟必须保持单调，不将32位回绕后的小值误认为合法；默认单调钟可自然越过2^32毫秒。所有已到期项在当前读时清理；这只是已约定的保守本地策略，不声称复刻原多项压缩/Windows帧时序。

调用者负责串行化与真实write guard登记；发送调用返回后可再次record以保守延长同ID。可能已写出的失败不撤销时间；模块不提供reset。owner隔离、同主人跨epoch/刷新恢复、启动>966ms等待由root持有该对象的生命周期实现。模块不拥有或修改背包、属性、资产pending/unknown、收据、I/O；时间到期不能确认消费或解除未知资产锁。

## 验证与限制

实际执行：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_*consumable*.py' -v
```

结果：**65 tests / 0.020s / OK / exit0**，其中本任务新增16组。覆盖固定SHA/56项完整字段与证据级别、反例、独立副本、未知ID和旧族隔离；全56delay严格边界、同ID跨槽/不同ID、20项容量和首次释放、同ID发送返回延长不缩短、零delay/浮点时间、越过u32范围、无效与回退时钟、严格参数、独立snapshot及无资产副作用。已有角色/宠物纯消耗模型测试一并通过；未另造全经济测试或重复实服验证。

保留：当前SQL/内存批准、公共会话/真实发送、正常UI、当前取得/使用/恢复、原Windows跨场景/帧时序、原多ID清理压缩与20项临界行为均未由T847验证；不得将上述合成用例称原程序执行或服务器冷却拒绝。

未联网/API/SQL/Chrome/游戏/凭据/共享缓存/共享原目录写入；只读复用主库venv，禁写pycache。未产生 `var/t847` 或其它独有未提交产物。提交后停止写入，待root验收后按里程碑规则归档/清理。
