# T996 · 抢夺术公共接线独立有限审查

审查基线主库 HEAD `7a50442e59c751e895c18911fd9d2980cf27354c` 加 root 未提交公共接线。只读主库，没有产品修改或提交。全部探针、冻结源码副本、日志与报告位于 `/private/tmp/t996-exclusive`。未联网、读取配置/凭据、执行SQL、游戏/账号操作或进程控制；使用现有合成/历史无认证夹具和内存 writer。

## 发现与修复复核

**P2：新 entry 清共享缓存后，部分跨家族历史 request_id 可以再次发送。已由 root 修复；独立复核双向零新增写入。**

原 `owner_snatcher_session.py` 的 cast_owner_snatcher 历史检查只含本家、pet_heal、evasion及last，漏 fireball/monster/area 各自保留历史。反方向，高层 monster/area cast 既没有检查 snatcher_history，也不会自动经过低层 snatcher 的 wrapper。同 entry 的 skill_requests 能挡住，且 last恰为原操作时能挡住；缺口需要另一完成操作覆盖last，再通过生产 reset_skill_entry 清本entry缓存。

有限真实锁复现使用原拒绝码3完成两次操作，不需要造MP回复或跳CD：

1. fireball(request_id=X) → 99拒绝3 → snatcher(Y) → 99拒绝3 → reset_skill_entry → snatcher(X)。原版返回pending，并新增唯一真实Connection编码帧，其业务体为 `98 03 05 04 1b 00 00 00 00 00 00`。
2. snatcher(X) → 99拒绝3 → fireball(Y) → 99拒绝3 → reset_skill_entry → monster_stun(X)。原版返回pending，新增业务体 `98 03 04 04 1b 00 00 00 00 00 00`。

探针直接调用生产新entry重置方法以隔离ID池行为，没有声称运行完整真实66交接或服务器。本缺口属于共享owner技能ID域；pet_target独立ID池不在此命名保证内。

root修复在snatcher历史检查补齐 fireball/monster/area3；高层 monster/area各cast在shared request_lock内调用_snatcher_reused_id。`fixed_probe.py`独立复制新源码再执行完全相同的两个序列，均抛ValueError，frames数不变。原 `probe.py`/modules/probe-result/log 没有覆盖。

## 其它有限验证

- 初始冻结版15个owner_snatcher session检查通过，包含写前HP不计证且最终guard拒绝变化、目标替换不接受旧证据、同代死亡先到仍可归属晚99/MP/HP且不复活、名义伤害仅投影一次、迟到绝对目标HP覆盖、缺HP不确认、错误伤害重复恢复、随机0不重发、旧context不abort新world。
- 三个独立补探针通过：真实33B BC03含HP/扣MP仍不能替代HP BD；真实Connection.write后的drain期间收到HP/MP/99可在send返回前确认且仅一帧；三通道相同RX水位不计证，后续fresh包可确认。
- 快照代码静态读审：client复用_owned私有identity/zone捕获与Connection.lock内最终同步guard；新skill5编码固定零私有尾。capture hint只在写后/当前context/同target/result1解开名义伤害尾；其它99保持遮盖。HP专用观察只在严格5B BD03/index10分支调用；BC走普通stats而不会提供hp_packet。MRO无本家active时沿super回落。
- 五个相关会话模块（fireball、monster_stun、area_stun、area_heal、area_damage）加载的298个测试全部通过。这个数字含这些模块引入的fixture TestCase重复加载，不声明298个全都独立唯一场景。

## 版本与产物

初始指纹：start-sha256.json。第一次冻结快照：modules/及snapshot-sha256.json。核心session SHA256 `70684c9399888bae053662658d3b346f3371b804f9018b1d51c272b173f1e045`。首次结束与初始相比session发生root修复，记录end-sha256.json，原探针运行冻结副本不受影响。

- probe.py / probe.log / probe-result.json：原15项与两个“证明缺口存在”的断言，共17项通过；不是宣称原缺口修好。
- boundary_probe.py / boundary.log / boundary-result.json：三个新增边界检查通过。
- compatibility.log / compatibility-result.json：298项兼容通过。
- fixed-modules/ / fixed-sha256.json / fixed_probe.py / fixed-probe.log / fixed-probe-result.json：修复版两个双向拒绝检查通过。
- final-sha256.json：最终读取主库指纹及相对修复快照漂移项。修复只针对已复现缺口；没有扩展到产品UI、实服随机、自然HP归因、资源或数据库/runtime许可。

初次启动冻结探针因未复制公开cipher-table.json静态协议资源而失败，补复制该已跟踪非认证资源后正常运行；未读账号配置。独立审查没有发现上述有限范围中的其它可复现阻塞缺口，不等于全面实服验收。
