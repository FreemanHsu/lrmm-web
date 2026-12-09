# T1098 frozen handoff

候选 `t1098_recall_continuation.py` 仅复用 T1086/RootPositive/make_session 认证、召回证明和恢复机制；固定一次 active0→first empty5 召回、一次 recovery、正常 close。零 summon/cast/target recall。已对齐 --other-pet 入口、实际 T1091 deployment purpose、POSITIVE_OTHER_EXTRA 与 16MiB metadata partial；root 必须重新冻结 runtime/lease/source。

原 769 两召唤/other result_observed/target recall 已完成；caster第二recall仅通过 root_write_gate_4，无 dispatch/POST；原 failed 报告及 normal close770 保留。gate 后约240.725ms的真实 BD 将MP48→51。原PetUI离线复现证明源完整投影变化会清空选择并禁用按钮、sending期间选择会被拒且终态不自动重选；但本次无失败DOM/actionability轨迹，无法断言实际原因。见 diagnosis.json 与 ui_probe.json。

接续 UI 最多40秒只读等待满MP/无gate、sending、flight，然后一次正常选择并记录 source/validSelection/disabled，arm前再读一次；任一未知/超时停止，不force、不重试。等满MP仅降低本次自然变化干扰，不宣称保存修复。

必须先应用 positive_compare.patch：默认关闭 allow_cross_entry_packet_fields；仅fresh跨entry、self比较路径中其它五宠通过 matches_transfer_record 默认readdress=False后，在临时比较副本归一化96..99，其它116B、地址、decoded均严格，原raw/offsets/SHA先记录。同entry不放宽。回收后的新entry恢复直接复用 positive_other_compare，六宠全部stats严格。所有边界附原始120B与HPMP，fresh selected动态HPMP仍明确是未解决债务。

离线验证：原PetUI7状态零POST；patch probe9正反；原self单测新增2方法共10通过(unit.log)。entry_probe执行候选入口与真实positive_main至output mkdir前截停，核other参数/输出regex/源SHA集合相等/16MiB绑定；零HTTP、Chrome、输出目录创建。没有重跑旧认证/auto-cleanup整套probe，也没有live验收。

候选与patch冻结交root；主库/原件未写，未prepare/execute。根审已确认，后续唯一操作权/新fresh/lease/实际验证由root承担。
