# T1059 NPC300 公共接线独立只读审查

结论：本次有限范围内未发现阻断缺陷，也未发现可确认的非阻断产品缺陷。30 项 session、2 项 production Standalone、3 项 public entry 与 6 项额外真实 dispatcher 合成探针全部通过（共 41 项）。这不是实服、前端或持久化验收。

## 审查版本

任务起点 HEAD 5e379164；收尾实际 HEAD afc4a9d84e72fe36b59d2fb5567f0a9710de4085（root 继续集成中）。三份公共接线仍是未提交差异：standalone 6+/4-，npc_policy 1+，quest_action_profile 2+。实际检查文件 SHA256：

- npc300_guidance_session.py: 4fe825576c00cdd5ece699696b4e4dc5083f7414018b8de49294d9bd88a45065
- npc300_guidance.py: b36cc3c78da133d5ce7fda91ceb48526053b9755ee5e0c719f9a2bad3ca435c3
- standalone.py: 976340a84cd962fcbc105a9d95ddad9420b27b012d8bc06f530899038395ab6e
- npc_policy.py: 44ee3329473d7475d9ef98a120a27e8bc5c47f864156665abb3007e21396cfc8
- quest_action_profile.py: 6cf062d0226fbff633cf4402d0fa65e9f0c471836e9e23b88c246e7abd6768a0

## 实际接线核验

1. StandaloneBridge MRO 用 NPC300GuidanceSession 继承 QuestHandoffSession，保留旧链。初始化/reset/invalidate/skill receive/dialog/continuity 均调用 super。Standalone 66 重新建立世界及入口上下文后 reset；非 online phase 撤销 owner/quest/entry 后，经 invalidate_shop_purchase 仍把旧未决封为 unconfirmed。
2. standalone.py:570 的 42/43 先由 observe_quest 验证并投影；A7:825 先经过神树专用路由（仅匹配其所有权），否则走真实 DialogSession.receive/publish_dialog。publish_dialog 先触发实际 result 观察，on_packet 尾部再调用 observe_skill_learning→observe_npc300_guidance→continuity。A7 token 的 sequence 正是本包 skill_rx_seq。纯模型不能在完整前像/当前实投任务表检查之前确认。
3. 单次原生确认必须拥有已观察只读请求与菜单对象；完整七字段及完整 expected 比较；最终 write guard 再核原对象、owner/entry/zone/dialog、revision、pending/request 身份和全资产；pure write reservation 仅 guard 内一次。request_lock 防同步重复，缓存同意图只返回原收据；历史 ID 保留不重发。
4. 公共 generic300 仅 open1/select12。policy 无2/32/22；select 同时需当前 DialogSession 实有该唯一选项和 revision。map113 门同时进入初检及最终 generic send guard 的 menu_allowed。NPC300 专用 action 仅2/32。收到22菜单仅可显示，不能 generic 发送。
5. 完整共享门通过真实 Standalone.check_shop_idle 以及 skill gate；包括父级经济/技能、宠物召回/复活/合成、starter、storage、hero/return/target/positive。own pending 例外仅同步围绕本 operation 的快照，不泄漏给其它操作。production 测试对8个真实互斥门检查均拒绝。
6. 6A/6B 同 key NPC 替换在写入新实体前明确 invalidate_npc300_guidance_npc；6D 删除后调用 invalidate_npc，且位于 generic dialog-empty early return 之前。额外探针使用真实6B/6D，不以直接调用失效钩子代替分派证明。
7. generic close 只隐藏并保留 flow.pending；业务 pending 不释放。关闭后A7 status=closed仍必须满足同 request、原 pending.closed、revision、sequence/token。补测A7在先、关闭在中、167/165在后，以及双42在先A7最后，只有所有证据齐全后 confirmed。
8. terminal watch 保持稳定原收据，在普通 read1/read12后继续保护 check165/167 或 ask165；实际新业务 guard 成功才撤旧watch。read12后矛盾42实际触发 owned reconnect/abort，而不改旧 reply_observed。新合法 ask 的42不被旧watch误判。43不能补旧确认；状态变化后迟包不复活 operation。

## 离线结果与原日志

- session.log: 30/30，通过。
- standalone.log: 2/2，通过。
- public-entry.log: 3/3，通过。
- probe.py / probe-01.log: 6/6，通过；原始6B同资源替换、关闭A7后6D移除、A7先双42后且中间close、双42先A7后、phase撤销后迟A7/42、终态read12后迟矛盾42。

本轮没有测试失败，因此没有掩盖或修写失败日志。探针可用 `TMPDIR=/private/tmp/t1059-review PYTHONDONTWRITEBYTECODE=1 python3 -B /private/tmp/t1059-review/probe.py` 复跑。

## 核验边界与非阻断测试建议

原30项是简化Host，父级 SkillLearningSession 8个方法被 mock，不能独自作为真实MRO证据；这次补充了现有生产fixture及实际原始包探针。原生产 replacement 测试直接调用 invalidate_npc，建议将本次6B/6D及包序探针保留为长期回归，但这不是已发现产品错误。

使用的是内存 writer、合成 NPC/A7/42 与历史离线入口fixture；未连HTTP/游戏服/SSH/SQL，未读取凭据，未操作服务或实进程，未改仓库源文件。没有证明真实NPC部署可见性、路径、前端交互、网络重排/超时分布、数据库任务保存；persistence_verified 仍固定 false，实服仅能由 root 独立执行并按真实证据判断。
