# T882 · 技能13关键会话独立复核

root交新上下文短期只读代理。共同源为root消息中的集成commit；必读CONTRACTS末尾T877–879、research/T875对应文件、T876固定配置、实际area_damage_*、standalone/client/capture、UI与T881驱动。目标只复核阻碍真实单次施放的具体风险：failed/CD/不恢复、95一次多目标HP/死亡早到/换代、旧请求和恢复、失败尾脱敏、driver是否伪造或误判成功/资产。已有原源证据复用，不重做原反汇编/全功能盘点。

只允许写本task、var/t882新隔离目录；代码只读、不提交、不改公共文件、无实服/API/SQL/Chrome/凭据/进程/缓存操作。可跑有针对性离线复现；测试发现须给确切反例，区别产品/测试假设/边界。输出缺陷及位置/最小复现或有限无阻断发现结论，独有var归档清单；不把离线测试称实服完成。任务完成停止，root最终负责修复/验收。

## 独立复核结论（2026-12-09）

基线：先审`00bd82a3`的core/codec/UI/shared/单次driver，再审稳定会话`b0ad8738`；driver修正已复核到`9deea8d1`。仅只读源码与有界离线检查，未提交、未改产品/共享测试文件，未触实服/API/SQL/Chrome/凭据/进程或共享cache。任务到此停止。

### 产品接线复核

本次未独立发现新增会阻断正常单次13的产品缺陷。此为限定范围结论：

- `gateway/area_damage_session.py:122`核同client/world/epoch/入图与中心代际，接收期间不要求中心存活，所以同代先6E不取消；中心移除/换代结束未决，副目标按冻结身份归属。
- `:382`先验证整组投影；`:400`先暂存纯模型，再一次写入各目标HP并冻结行标记。95先到可投影、等33B主人BC补MP后确认；重复/恢复不重新扣血，不由95创造死亡状态。不同后续名单在pending阶段保留第一证据并conflict；终态冻结。
- `:337`经不读尾的skill_alarm处理99；failed释放共享pending、保留共享CD，只有unconfirmed/conflict走恢复。`:230`旧技能ID与历史请求互斥，`reset_skill_entry`沿原history保留且不升级ACK。
- standalone95/99/BC与continuity、client固定98、正常UI与quickbar/shared gate接线相符。UI副目标8191范围问题由root另行发现并交T878修复，本任务按root要求未重复调查或宣称已验该修复。
- 原表现、PK、实际成功/失败/多目标/死亡及断线切点仍待真实证据，不因此审查称技能13整体完成。

### 测试假设缺陷及已验证修复

发现`tests/browser/test_area_stun_live.py:356`（原00bd82a3/b0ad8738）的`damage13_proofs`把主人BC03判成31B；产品`gateway/standalone.py:763`正确要求33B。离线构造合法33B BC03（MP200→100）及95总1空名单，产品可确认而driver漏掉MP扣费，报`Actual13 exact ordered95 and MP proof absent`。若失败流出现33B异常扣费，旧driver同样可能漏掉矛盾。因此这是驱动误判，非产品扣费/回执缺陷。

已即时通知root；root以`9deea8d1`改为33B并新增`test_full_owner_bc33_cost_is_evidence_but_truncated31_is_not`。本任务同一有限输入复核修正后`adjacent_mp_debits=[{index:0,before:200,after:100}]`且`driver_verdict=accepted`，旧失败结果原样保留。旧8/11相关31B判断仅记录既有债务，未宣称已一起修复。

### 有限离线核查与独有产物

`python3 -B var/t882/check_session_bc33_and_capture.py`通过：复用生产dispatcher/Connection的无网络fixture；先95使HP100→77，再33B主人BC03扣100MP，confirmed且HP仍77、仅一个模拟wire frame；99码0/2–9/14/255携带非零尾0xabcd时均清零offset6/length2。所有临时fixture目录限制于var/t882，并由fixture清理。复用root已通过的core/session专项，不重跑全套。

需由root归档以下唯一产物后再清理var/t882：

- `repro_driver_bc33.py`：旧commit默认复现误判；修正commit用`--expect-fixed`验证修复。
- `driver_bc33_result.json`：旧误判原输出，不覆盖。
- `driver_bc33_fixed_result.json`：9deea8d1同一反例修正后输出。
- `check_session_bc33_and_capture.py`、`session_bc33_capture_result.json`：生产会话33B与99失败尾有限离线核查。
- `manifest.json`：上述文件SHA256。

没有新增实服证据；驱动输出仍为`observed_*_requires_asset_review`，须root按完整快照实际核资产差异及恢复再判断本次交付。
