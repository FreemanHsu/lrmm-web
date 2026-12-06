# T013 · 普通 HP 药水单次意图模块交付

状态：待主 agent 顺序审查集成。日期：2026-12-06。基线 `688a40cf16e91117f9b97265ca8b126da77191cf`；隔离 worktree `/Users/jun/.codex/worktrees/t013-hp-module/lrmm-web`。仅交付 `gateway/consumables.py`、`tests/unit/test_consumables.py` 和本文。

## 实现与依据

已读主仓库 T013 任务、T011 `hp-item-use.md`、现服只读表证据 `t011-hp-item-server-data.json`、二进制指纹 `current-server-fingerprint.json`，以及基线 CURRENT、CONTRACTS、inventory_ops、gameplay。现服表匹配 3704 / type 2 / equip_type 0 / maxCnt 999 / HP effect 65535；指纹匹配 T011 的服务端静态研究。没有自行联网或消费验证。

- `hp_use_request(slot)` 固定输出三字节 `84 slot 03`，只接受严格整数 0..79，拒绝 bool。
- `HpItemUse(request_id, source, item)` 复制完整源记录。只接受 `slot/item/count/duration/option/option_level/synergy/synergy_level` 八字段，全部严格整数；slot 匹配源，item=3704，count=1..999，其余五属性=0。缺字段、额外字段和未知属性拒绝。
- `public()` 复制且只含 `kind='use_hp'`、request_id、source_slot、原始 item；观测不改请求去重依据。
- 源槽更新或 full 快照才建立 `observed_slot`；其他槽更新一律返回 None。原数量不变保持待定；恰少 1（原 1 时清槽）且已收到角色 HP 才返回 confirmed。其他源记录返回 conflict，包含未收 HP 时已出现的不一致。
- `observe_hp` 接受严格整数 0..65535，保留绝对 HP，只有已观察源槽才检查消耗条件。两类事件可乱序。重复包只观察替换后的状态，不执行额外扣减。
- 满 HP 同值仍可确认消耗，保留原版行为；不判断 HP 必须增加或等于最大值。无事务 ID，因此 confirmed 只描述资产及 HP 已观察到，不证明精确因果。

## 离线验证

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_consumables.py' -v`：14 项通过。

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_consumables test_inventory_ops -v`：24 项通过。覆盖请求字节及边界、严格类型/普通物品、复制隔离、HP-only/slot-only、两种事件顺序、最后一件清槽、重复包、全量不变、全量消耗、无关槽、错误记录/数量/属性、满 HP 同值及 HP 边界。测试只使用合成记录和现有协议解析器，无资产缓存依赖。

另曾尝试同时运行 `test_gameplay`：共 29 项，27 项通过，2 项旧会话测试在 `StandaloneBridge -> RUNTIME.mkdir` 创建隔离 worktree 的 `var` 目录时被沙箱拒绝，尚未进入测试主体；未提升重试这一超出纯模块范围的会话初始化。最终验证收敛到上述 24 项纯模块测试。此限制不是模块断言失败，也不宣称全套会话测试通过。

`git diff --check` 通过。未修改 standalone/UI/其它公共文件，未生成资产缓存、读取账号配置、联网、发包、操作角色或消费实物。

## 集成边界

由主 agent 实现 expected 比较、死亡/未知 HP 与最大 HP 校验、共享互斥、epoch、request_id 校验/防重、超时重同步、会话和 UI。角色 HP 事件才调用 `observe_hp`。调用方先应用服务器槽更新，再传入 string-keyed pocket；完成或冲突后由调用方移除 pending，换代时丢弃意图。

本模块未实施实服请求/回复、浏览器、网关入口或持久化验收。
