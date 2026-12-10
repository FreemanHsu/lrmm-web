# T1176：057 续购包装器有限审查

结论：本次限定差异未发现新增阻断；仅授权另一次 fresh 057 入图后的正常 201 取得阶段，不能把原 T1170 failed 改成成功，不能重放已完成回城。

审查包装器 SHA256：`ca7edbbf451f89019696d9abaa24bfd676f7fffe324c71fdb356d533818f52e3`。与原 T1171 最终包装器逐行 diff：新增固定失败前缀引用、057 fresh 全资产映射、完整 arm/dispatch 快照；acquire 改 12 move / 600 秒 / 1 buy ≤2500GP / 0 return / 0 enchant / 0 resync。原认证、独占连接、自动恢复 cleanup-only、正常 close 算法未变；原 return/gate 方法仍留在复用类，但正常 fresh057 flow 不调用，回城请求已在允许表之前拒绝，003 移动也拒绝。

`continuation-probe.py` 抽取实际 AST，未执行 wrapper main/attest/prepare/execute，无浏览器、网络、服务、进程或凭据访问。23 项有限检查通过：实际 failed report + root audit + offline798 连续性；实际797末态派生新799（仅合成新entry/计时/packet-local96变化）由真实 PetView/全资产 helper 接受；错 report/audit SHA、错map、GP、其他袋项、876源、再次扣回城源、raw92、超计时均拒。资产拒绝在独占认证认领之后、baseline 设置之前发生，保留 own close 能力。12th move允许，13th拒；回城、NPC、enchant、resync、003 gate move和到期拒。新增两个阶段快照确为独立完整副本；记录 preimage 不等同实际已发送，仍由原 requests/guard 决定发送事实。

实际原件保持：T1170 report SHA `ea6cf20579899122d0b54568a023d1541d72871698010fc29953c162ded85c3f`，status `failed`；唯一回城8593×94→93已证，零采购/强化。057/(94,107) 完整前像可用于下次 fresh 比对，不能直接当作实时操作依据。新鲜入图、NPC可见与近距、当前报价、实际交易结果仍由既有 flow/guard 当次核实。全局 vital rollback 债务未解决，不宣称数据库保存或新实际业务完成。

# T1175 执行源归档补充

原审计原件和日志均保留。`execution-source-archive-proof.json` 独立只读解读 tar，不解包写主库：567 成员集合与原 report.source_sha256 完全一致，各成员 SHA 完全一致。归档 `docs/evidence/t1170-acquire01-return-prefix/execution-source.tar.gz` SHA256 `c4e10759a5e391fb47cd7d0323a9340d8cd2036a2b31240fdb4bc90e39212c76`。

主库之后授权集成 T1174 helper 修复，故原审计中的“当前源一致”只表示原审计时点；执行历史证据现在由冻结 tar 与原 report 交叉证明，不用现盘重新冒充原运行。原 T1175 REVIEW/audit/probe 未覆盖或重写。
