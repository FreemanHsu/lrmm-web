# T711 自有出战宠治愈纯协议与结果跟踪

2026-12-08；基线 `1c7431c`，工作树 `/Users/jun/.codex/worktrees/t711/lrmm-web`，任务分支 `codex/t711-owned-pet-heal`。本任务仅新增本报告、`gateway/pet_heal_intent.py`、`tests/unit/test_pet_heal_intent.py`，离线交付待 root 验收。没有 session/UI/实服成功声明，没有网络、服务、浏览器、SQL、配置或缓存读取，无独有 var 产物。

依据是 root 主库 `docs/tasks/T709-target-skill-contract.md`（基线工作树没有该新增报告，已按派单只读主库此文件）及当前 `skill_cast.py`、`skill_intent.py`、`skill_session.py`、`owner_pet_session.py`、`pet_control.py`、`pet_lifecycle.py`。复用已证 98/99/BD/BC 和目标语义，没有重新研究原二进制或扩大技能许可。

## 交付接口

`pet_heal_request(owner_entity, slot, identity)`：固定 11B `98 03 06 slot owner:u16LE identity:5B`。owner 限 0..1023，与99的10位目标域一致；slot 限0..2。所有数字严格原生 int，拒绝 bool/float；identity 严格原生 bytes 且恰5B，不解释内容。错误只给静态文字，不包含私有输入。返回的98不可记录，必须由当前 GameClient 提供身份，HTTP不可传入私有身份或协议owner。

`PetHeal(request_id, owner_entity, slot, generation, resource, before_mp, before_hp, max_hp, barrier)`：固定6lv5/70MP，不接收其它skill/level/cost。request_id沿现session约束为1..80字符ASCII字母数字、`-`、`_`；generation正整数，resource1..65535，before_mp70..65535，max_hp1..65535，before_hp0..max_hp，barrier非负整数。PetLifecycle从next_generation=1开始分配宠物；OwnerPetSession中generation=0仅主人运动对象，不适用于宠物。

`public()`恰返回 `kind='pet_heal'`、`skill=6`、`level=5`、`target={slot,generation,resource}`、`expected={mp:before_mp,hp:before_hp,max_hp,cost:70}`、request_id、status、mp_observed、hp_observed、success_observed及已见时的raw_result。无owner/identity/99尾部value；嵌套对象是隔离副本，不保留输入stats或alarm对象。

- `observe_owner_stats(values, seq)`只认索引11，绝对MP必须恰好等于before_mp−70。
- `observe_pet_stats(slot, generation, values, seq)`只认匹配槽与generation的索引10，范围0..max_hp；满血同值合法。主人HP、宠物MP都不补另一通道。stats为索引0..13、值u16的dict，支持单项BD或完整BC映射。
- `observe_alarm(parsed99, seq)`复用skill_alarm的解析结果，只匹配caster3/skill6/所选target_kind槽/owner target_id。1为成功证据；2/4/6在未见成功时rejected，先见成功再收到这些码则conflict；其它全部unconfirmed，含3/5/7/8/12和0/14。属性更新可能是自然变化，因此它们本身不将拒绝升级成冲突。无9A依赖。
- 三证齐全才confirmed。`finish('unconfirmed'|'conflict')`由session关闭未决窗口。所有终态锁存，晚到成功/拒绝/非法输入不会改写终态。
- 三通道共享单调RX水位，初值barrier。每个合法fresh输入（包括未关联目标）推进水位；旧/重复seq先忽略，不可用同一seq跨通道凑三证。新输入校验失败不推进水位、不改变公开证据。不同真实消息可以任意先后，但调用必须按实际接收顺序并使用实际全局seq，不按逻辑重排。

## MP保守边界与root接线

MP不等before_mp−70只不记证据，保持pending；不将自然回复、任意下降、99成功或广播数值当消费确认。若自然回复夹在前像与真实扣费之间，可能服务器成功却达不到固定绝对值，后续应超时unconfirmed并权威恢复，不能盲重发或退款。恰好扣费值一经观测，其后自然回复不抹掉已接收证据。该谓词仍无事务号，不能单独证明因果，依赖session独占窗口、连续接收与fresh前像；实际验收还需按T709核相邻权威MP及保留自然恢复。

root接入时复用共享技能ID/锁和current client/world/zone/epoch绑定、owner_pet_context/entry_generation、冷却、单pending、写前guard及超时恢复。宠物HP只从OwnerPetSession成功应用后的同一活跃generation BC/BD传入；禁止旧/retired投影、入图67、重登快照倒填。主人MP走原own BD03/BC03观察通道。99沿原严格parser，不开放raw请求。若root接线会在同一seq调用多个通道，应先按actor选唯一通道，而非重复分派同一事件。

目标移除/换代、死亡、context失效必须先finish并关闭旧窗口；纯模块无法自行获知生命周期。数值HP=0是合法协议观测，单元测试覆盖它的数值范围，不表示开放死亡目标治愈。目标maxHP、技能等级、位置/距离≤8、静止证明、技能/资产/战斗并发、目标资源服务端拒绝权由session/T709契约守卫。编码器和纯跟踪器不授予这些权限，不写世界数值。

## 离线验证

均在任务树用主库venv、`PYTHONDONTWRITEBYTECODE=1`，只标准unit，不读取账号资源：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_pet_heal_intent.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_skill_cast.py
/Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_skill_intent.py
```

结果：新专项19/19，旧codec20/20，旧SelfHeal21/21，共60通过。新专项覆盖3槽×owner0/1/255/256/1023、严格identity类型长度及错误不泄漏、六种三证顺序与满HP、单项/完整stats、错误actor/槽/generation/owner/skill、barrier/重复/重排序、MP自然/非exact、未知u8结果全集、安全拒绝/冲突、终态锁存、非法输入原子性、public允许字段与隔离副本。未运行全默认套件，不把这60项算实服或session验收。

## 验收欠项与停止点

root后续接session/UI、共享锁与生命周期guard，执行必要离线接线和真实已有6lv5/MP≥70/存活出战宠的有限样本。真实施放、地图/距离/目标条件拒绝、断线/部分回复恢复、实际资产/存档和Windows目标表现仍未验证。MP夹自然回复保守未确认是明确边界，不据此放宽确认。子任务提交后停止，待root验收集成与里程碑清理；无其它文件或临时证据需要保留。
