# T1617 — 已证当前怪物78的出城守卫窄兼容

仅候选 `slot2_exit_assets.py` 与相对安装版的 `slot2_exit_assets.patch`，未改公共源、T1615原件或认证/导航。原counter.VISIBILITY不变；只有本层已严格证明的当前kind4 78会从送往counter.entry的**比较输入**分离，原rows/state不改，完整原78和解析观察仍返回。

## 原实际阻断与本次核验

实际 `var/t1582-exit01/report.json:entered_003`，epoch903，bridge2356881141.868166；其当前原包前缀包含78 `781580021dc024bd7c100a1f`，received_ms2356880028.770708。此前已出现4:21。两条kind5 NPC6A和五条kind4 6A/6C合计global entity_generation7；一条kind4 6D已真实移除。`actual903-visibility.json`记录完整有限前缀观察/解析；当前怪物子投影（含received_ms、entry_generation、motion_revision）与原state逐项一致。**这不是slot2资产实测，也不重分类原T1582报告。**

原counter.entry因78不在VISIBILITY必拒；不能将全部6A/B/C喂给只接受kind4的T1592函数，也不能简单把78加入全局允许集合。

## 最小修复

新增 `remote_visibility(epoch,selected)`：必须有本epoch唯一66锚，从空当前实体集合重放每个实际可见性事件。kind4严格调用现 `owner_pet_positive_assets._remote_monster_tail`，沿20/20/26/3/12B长度及原entity_entry/entity_motion；只有当前已知key/id/entry_generation/motion_revision允许78/6D。错epoch不借旧集合，移除后78拒，重新entry按真实序列新代次。

非怪6A/B/C沿生产entity_entry验证，仅计global generation并保留metadata/原行供counter；NPC6C不会被当成怪，也不替它开放78。非怪6D必须原3B且已知kind域，保持原行，不作为怪删除证明。非怪78、本白名单外包仍拒。

`entry`先验证远端子投影与实际world当前kind4键集合及全对应字段、global generation、原78数量（跨B0用已证counter_base）；再把**仅当前prefix内已证78**从比较行分离给原counter.entry。其它原行/所有主人和宠资产完全沿原验证。返回原raw_count和filtered_entry_raw_count分别明示，不把过滤数冒充原捕获数。

`gate_proof`的oldtail允许78之前，先从完整旧entry原前缀+旧尾重放相同可见性证明；不是用宽松opcode集合直接放行。旧prefix/current代次身份必须存在，原75/B0/BD、transport、新entry、完整资产/HPMP/timer门保持。返回old_remote_visibility留存证据；任何失败不推进原ledger。

**死亡边界**：原entry已报告status1则原值保留，78只更新motion而不复活；移除从集合真实删除。没有新开放6E/攻击/伤害/XP，也不把任意死亡尾当无害visibility：原未知/业务包仍明确停止。

## 检查与原失败

`check.py`加载独占完整候选，复用T1615公共测试候选：17项旧检查通过。另实际903仅visibility重放通过；8新有限例：合法新entry78、缺entry、错kind、stale旧epoch、坏长度、removed后78、旧prefix怪→oldtail78、原dead entry状态保持。全部移动/slot2 gate正例明确synthetic，输入不变。

check01首次失败是本候选用原strict_equal比较含float received_ms的完整远端投影；实际值无差异。原源码留 `slot2_exit_assets-before-float-proof.py`，日志不改。修正为既有 `c.raw_equal` 全JSON严格比较（有限时钟已由prefix校验，数字类型仍不隐式强转）；业务body/计数/身份门仍原strict。check02首轮修后全部通过。

未运行live/main/浏览器/网络/SQL/服务。root执行来源闭包需纳入新增直接依赖owner_pet_positive_assets及其现纯imports；不把本有限检查当认证、实际slot2出城或保存验收。
