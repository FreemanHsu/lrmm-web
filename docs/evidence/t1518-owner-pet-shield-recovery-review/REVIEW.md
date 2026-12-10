# T1518 · 实际零业务重登/恢复独立验收

有限接受 T1516 的实际完成态重登与一次恢复：890→891→offline 892，租约已 released。仅接受流程与保护资产的既定范围；**活动宠 MP 再次发生真实回退，生命保存未通过**。原 880→882 主人 +22 原因未明债亦保留。

## 原始证据与独立重放

本项只读实际原件、纯 reducer 和提取的认证 AST；未导入根 wrapper/根审计入口，未访问网络/SQL/游戏/浏览器或控制进程。`audit.py` 重建结果后才与 root-replayed-assets/root-audit 对比，没有仅凭其 passed 字段接受。

- 140 条实际捕获 RX：890/891 各完整 66、8×67、68、43、44、2×46、4A；各 36 条早于 66 的活动宠 BC、12 条 6A；BD 分别 8/6。未出现 99、85、BE、45 业务包。
- 固定四条 HTTP 200 为 login/select/resync/logout；无施放、移动、经济、召唤等重放。同 entry 硬刷新零 POST。原 888 技能 7 收据仅以精确 `prior_session=True` 历史记录存在，没有补造确认。
- 以真实 888 最后完整前像 + 原空尾 + 实际时间区间重放至 890；以真实观察到的 old-close 边界和 890 全部尾包重放至 891。7 个完整实际 observations 逐一重证，保留八宠完整原始来源及非生命属性、库存/装备、九 timer、GP/SP/旧技能/44/主人等保护。
- 主人原 888 尾 MP887 == 890 新66 MP887；随后两条实际 BD 为 887→909→915，891 新66 MP915 严格匹配。GP 始终 4144069835。
- 九 timer：888→890 六 type2 各减586（实际墙钟界598），三 type1 各减9（真实在线包络界28）；890→891 六 type2 各减8（界18），三 type1 各减6（界19）。这些是原守卫的保守上界，非精确在线时钟。
- 最后完整891之后实际三条宠 BD：543 HP13306→13316，两只非源宠 MP729→746；主人仍915。尾部是严格 reducer 投影，**不是**尾后新的完整公共快照。

## 明确重现的生命欠项

| 对象 | 888 真实末/尾 | 890 新67 | 890 真实尾 | 891 新67 | 891 末完整 / 尾 |
|---|---:|---:|---:|---:|---:|
| active1 /2035 MP |747|712（−35）|746|712（−34）|729 /746|
| active2 /2034 MP |747|712（−35）|746|712（−34）|729 /746|

两次下降都来自原新67，完整原包和结构化 `pet_cross_entry_vitals` 保留在 `audit.json` / `asset-replay.json`。现有完成态资产规则把这些列为已观察但未解决的跨 entry 生命差异，**不是允许将其宣称正常保存或技能效果**。自然回复不抵消或解释保存回退。

## 认证、关闭与权限

初始认证用真实 login_roster 对应的事件前缀重放纯 `auth_boundary`；根边界稍晚多观察到一条可选 manager RX9，已独立分类。恢复只读现有 journal 的既有白名单过滤函数，25 条安全 metadata 交给归档 `auth_progress` AST 重算：890 完整 login/manager/zone close → 891 manager1，未使用额外认证；与原 accepted proof 一致。

恢复边界是首次 HTTP 观察到完整 old-close 且新66尚未到达，mono与UTC按真实起点核算，原890尾在边界前、新891包在边界后。没有把该观察时刻称为精确 socket 关闭时刻。实际总窗口17.732912秒。终态 offline892 / last_close891全部三角色 complete，与已存 offline-after 和 released lease/runtime/预算绑定一致；本审没有新的在线观察。

## 来源：两集合分别核验

1. 当前执行 tar 精确604普通成员逐SHA == 原 source map/runtime；570 tracked成员与执行Git `19a5dbe203551c9f6c9ddad6ac8dfe121c7f4fc8` 原字节相同，34非tracked由tar/source map绑定。加载backend仍为7b81d87c的部署来源，未混称当前执行提交。
2. `opaque_evidence_sha256` 精确等于 pins 中历史tar子集；原 T1509 大tar独立逐文件SHA及其603成员集核验，不嵌入当前tar、不当缺源码。本次前后再次核SHA未变。
3. 旧遗漏7个tools本次已显式纳入604/runtime/tar；本审实际观察的239个导入模块/显式纯依赖均核对应原SHA。此结论仅覆盖所核清单及已走重放路径，不夸称所有假想运行分支。旧888的来源限制仍保留为 false，不能追认旧runtime pin。

## 产物、首次失败与限制

复现：`python3 -B var/t1518/audit.py`，只读原件/既有白名单本地journal，写本目录。`input-sha256.json` 固定原件；`asset-replay.json` 保存桥接/7观察/尾；`entries.json`、`auth-initial.json`、`auth-metadata.json` 保存有限原证重算。

首次 `audit01.log` 的断言失败来自本审假设：根认证安全事件含稍晚id158的manager9，而较早login_roster末id157。原脚本保留 `audit-before-roster-prefix.py`；第二轮改为以**真实快照所对应事件前缀**重放，再单独核唯一晚到可选manager9及其时界。未更改任何实际快照/原报告，没有削弱认证门。`audit02.log` 有限通过。

`effect_verified=false`、`persistence_verified=false`、`global_pet_vital_rollback_resolved=false`。本次 completed reentry/recovery 的有限接受，不代表护盾效果、宠物生命保存或整个功能全部闭合。没有所选保存动作；本审也未播放/验收BGM。
