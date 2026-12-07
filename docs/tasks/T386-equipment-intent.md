# T386 · 普通装备穿脱资产确认模型

2026-12-07。离线实现，基线 `05aa504`，隔离树 `/Users/jun/.codex/worktrees/t386-equipment-intent/lrmm-web`，分支 `codex/t386-equipment-intent`。仅新增本记录、`gateway/equipment_intent.py`、`tests/unit/test_equipment_intent.py`，不改已有codec、公共接线或研究材料。已读 CURRENT、CONTRACTS、T035、装备codec/gameplay解析、SaleIntent实际前后状态范式，以及主库已提交 `1e8b8fa` 的T385合同；T385无需混入本三文件提交。

## 实现与交接接口

```python
EquipmentIntent(kind, request_id, epoch, *, actor, pocket_slot=None,
                equipment_slot, inventory, sequence)
intent.payload  # bytes，复用equipment.equip_request / unequip_request
intent.public()
intent.observe(body, epoch, sequence, *, inventory_before, inventory_after)
intent.finish_unconfirmed()
intent.finish(status='unconfirmed')  # 仅允许unconfirmed或conflict
```

`kind`只接受`equip`或`unequip`；actor裸u16，装备槽限定1..10，背包槽0..79。源必须完整记录、item非零、count1、duration0；保留非零option/option_level/synergy/synergy_level，9004历史记录不被错误排除。穿上要求目标空；脱下拒绝调用者指定任何非None的pocket_slot，模型计算前像首空，满包本地拒绝。payload只编码已有88/89，没有HTTP price/profile或客户端目标背包落点。纯模型不判断某物品是否已审核非堆叠，也不把构造成功视为发包许可。

`public()`深拷贝，精确键如下：

```text
kind: equip | unequip
request_id, epoch, actor
pocket_slot: 穿上源槽 / 脱下服务器预期首空槽
equipment_slot: 请求装备槽
item: 发送前完整源记录，含原容器slot和七个record12字段
status: pending | assets_confirmed | unconfirmed | conflict
inventory_observed: 精确85资产证据是否已收到
equipment_observed: 精确自己8A/8B资产证据是否已收到
assets_confirmed: status是否为assets_confirmed
stats_observed: pending窗口是否收到合法33B BC03
```

public.item的slot是原位置：穿上为pocket_slot，脱下为equipment_slot；比较移入记录时仅改变slot，其他七字段必须逐项精确相等。`stats_observed`只表示窗口内收到包，不根据数值增减猜因果，不证明所有角色/宠物属性完成；终态后不再补字段。需要持续属性投影时由session的权威reducer处理。

## 证据和状态边界

- 每个有效新序列先用真实`inventory_delta`/`inventory_entry`/`equipment_event`重放给定完整前像，要求与调用者传入的实际后像严格相同，包括所有无关背包/装备槽。伪造前后变化、畸形包及非法类型原子抛错，无内部状态部分更新；适配器应转恢复，不重发。
- 再核实际前像等于上一个接受的完整状态，漏事件或断裂为conflict。有效85必须选定源清空(mode0)或首空新增(mode1)，完整前后记录与计划一致才记inventory_observed；同值或重复包不能制造新收据。
- T385已证同步发送顺序为穿上85→BC03→自己8A→可能宠物BC，脱下85→BC03→可能宠物BC→自己8B。因此资产确认只允许85先于自己装备包；反序装备变化判conflict，不沿用T035旧“任意先后”描述放宽。BC03及宠物包允许穿插，但资产双证不以属性观察为必要条件。
- 自己的预期8A/8B必须目标槽一致、完整后态一致；8B只接受reason0。意外槽、错误完整记录、reason2或其它reason为conflict。其他actor的8A/8B只解析且必须保持本人inventory不变，绝不提供证据。
- 同epoch新序列的完整68一律unconfirmed，不用恢复全量补ACK；旧epoch或不递增sequence在解析前忽略。单侧pending，静默不能归因特定业务拒绝；finish只封闭为unconfirmed/conflict，不能手工制造成功。
- 所有终态锁存。正常终态名为`assets_confirmed`，不是全效果/持久化完成。无传输、自动回滚、经济重试、费用或资产副作用。

Session仍负责可信profile/maxCnt/等级/type/允许槽/blocked限制、ready与完整快照、原始expected核对、client/world/zone/epoch归属、共享资产锁及request_id去重、角色与宠物权威属性变化、金币等额外不变量、超时与恢复、持久化验收。本模型不得据允许非零附加推断9004已实服；T385的5910、6162和9004仅实施/样本依据。

## 验证

本隔离树使用macOS现有`python3 -B`，无localconfig或cache依赖：

- `python3 -B -m unittest discover -s tests/unit -p test_equipment_intent.py -v`：19项通过，0.041秒。
- `python3 -B -m unittest discover -s tests/unit -p 'test_equipment*.py' -v`：53项通过，0.158秒（新模型19 + 既有codec16 + 被动session18）。没有运行不相关全套。
- `git diff --check`通过；最终提交前再次检查三文件范围。

测试用生产gameplay/equipment解析函数生成实际前后状态，包含独立literal 85/8A/8B字节和历史68记录。既有fixture SHA `94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f`固定；历史equipment[6]=9004、option8/10、synergy194/24、duration0完整保留。历史fixture只证明持有，后续85/8A/8B均明确构造，不能称真实收包。

覆盖穿脱正常双证、1..10含7/8候选、背包首空0/1/37/79、满包脱下拒绝/满包穿上允许、占用/源空/叠堆/时效拒绝、多附加逐字段变化、远端u16不截断、全量68前/中/后态、反序/缺边、同值与重复包、过期及未知reason、旧epoch/sequence、漏包连续性、全包无关槽变化、畸形截断/尾部、布尔浮点类型、原子失败、深拷贝和全部终态锁存。角色BC同值合法，宠物BC/BD不被误判成资产变化。

## 未实测及收尾

未联网、访问18800、SQL、凭据、原客户端、共享cache或任何进程；未操作真实装备/角色/宠物。此提交不包含HTTP/UI/锁与恢复接线，也未验证真实穿脱、真实中断恢复、当前配置或退出保存。复用已验基础，后续由root顺序集成并按可玩闭环验收，不以本报告作为审批节点。

本子任务交付后停止写入。里程碑清理由root核实补丁已集成、任务已停止、无独有产物后执行；本任务必要证据及可复现测试全部在三文件/既有fixture，没有仅留var的必要材料，不自行删除工作树或分支。
