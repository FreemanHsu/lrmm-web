# T1506 公共集成有限独审

结论：本次限定范围未发现执行阻断。结论绑定 source-sha256.json 中读取的工作区源码，不把未提交公共修改等同旧 HEAD。只写 var/t1506；没有修改公共代码、重跑默认回归、浏览器、网络、实服、SQL、VM 或服务操作。

## 公共链与可信来源

- client.py:480 的新增参数为 kw-only skill/level，旧调用默认仍2/7；封闭 codec 先验证允许组合。私有5字节仍只存在既有 GameClient sender；其 current_write 在原 Connection 写锁中同时重核 socket/identity/guard，再同步调用 written。没有新增公开身份字段或任意技能raw接口。
- standalone.py:274 双 provider 分别核现 self_effect_profile 两个完整七字段，键集、真类型、数值全部一致才投影对应 owner-pet profile；无 HTTP profile 输入或新静态 fallback。self_effect_profiles 是沿用 T697 已核配置的固定可信适配，并非每次读当前数据库或服务器内存。本轮独立核既有 T697 证据文件 SHA=802a92c73ea13eda63fe54f83ef273e8c39d05dd66b53b7b4e3bd440d968c9bb。该配置与原关系2事实各有边界，不凭self参数推断宠效果。
- owner_pet_positive_session.py:45 对列表长度/顺序/重复/完整profile再核；非法整集合返回空。旧 singular仍只2。cast:194开始在同request_lock核expected真int、封闭组合、全部历史/请求ID、共享容量与闲置门；selected profile冻结，实际write再次_opp_selection，shared CD只在written按被冻结profile记账。旧2 sender仍不传新增kwargs；新7显式传7/5。
- 统一 pure 模型/99/主人stats RX水位沿原观察路径；另一skill99不能作本次成功。owner_pet_positive_session.py:318起按完整前后owner/pet状态核连续性；没有要求target45、添加倒计时或将result_observed改confirmed。旧entry/unknown恢复仍由已有归属和保守停止控制。
- 反向ID门仍在原锁内：self_evasion_session.py:247、pet_heal_session.py:231均拒owner-pet历史ID；本家:219缓存核完整intent，:226历史核两技能共用。现有根integration的queued历史覆盖与新9项跨技能/CD/撤销覆盖已读，未重复运行。仅一次历史缓存的既有范围未扩大成永久ID登记。

## UI、流程与原验收复用

owner-pet-positive-ui.js 与 T1502冻结候选一致。plural存在时严格权威，缺字段只允许旧2；skill/level/cost/profile随preview/flight绑定。HTML技能select位于target前，旧ID不变。world-player.js:807公共门用ownerPetPositiveOwner跳过自身busy，其它入口仍经统一busy门；ownerPetPositiveGate只检查其它UI，避免自身递归。actionUIs统一sync/event/clear仍含该实例，旧self入口/快捷栏没有改成目标宠入口。

test_self_effect_family_live.py:1532 在任何UI操作之前检查assets.profile严格匹配selected profile，仅旧2保留历史无profile适配；新7不能误用60MP守卫。完整assets、未知不继续及单次预算沿原层。本轮只核公共接口与这项修复，不取代完整驱动/资产审计。

实际读取两份既有正常浏览器离线报告：新7 16 checks、旧2 14 checks，均passed/errors空/forbidden空/source_hashes_stable=true。两者明确synthetic_events=true、actual_server_receipts=false、pure_production_receipts=true。与本轮源清单重合的5个文件均SHA一致，报告SHA见checks.json。没有用浏览器检查宣称新7实服成功。

## 本轮新增窄组合

```
python3 -B var/t1506/model-public.py
OWNER_PET_POSITIVE_UI_SOURCE="$PWD/web/owner-pet-positive-ui.js" node --test var/t1506/model-ui.js
```

仅1组：当前真实OwnerPetPositive(7,5)生成10条明确synthetic轨迹、29份public，送当前真实UI validator/applyOperation全部通过。涵盖两证顺序、自然MP后扣费、未知/矛盾回复、错旧60消耗、maxMP变化、partial超时、旧2回复隔离。复用现测试fake DOM/live开头，不运行其它旧测试或任何实际transport。日志model-ui.log；首轮通过，无失败可伪称保存。

## 非阻断项与限制

world-player.js:808共享busy提示仍写“出战宠物强击选择”，新7预览时其它入口也会显示此词。建议后续改为中性“出战宠物技能选择”；这不改变锁/准入/发送，不构成本轮执行阻断，未改冻结源。

没有重新独立执行已过23纯/18旧session/9新session/5公共integration/17JS矩阵，也不声称默认回归结果。新7实际、效果/结束/收益/保存、Windows与原MP/活动宠生命债仍未由本审查证明。
