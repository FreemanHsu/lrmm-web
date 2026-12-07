# T542 · 普通购买可实施合同

2026-12-08；root分派基线 `0d90dbb`。只新增本任务单与 [ordinary-purchase-contract.md](../research/ordinary-purchase-contract.md)，不改生产、CONTRACTS、矩阵或Git；无网络/SQL/game/browser/registry/配置凭据/进程/cache/原目录写。已完成离线合同，交root验收后停工，无提交。

交付结论：

- 一个 `OrdinaryPurchase` 承接配置驱动的单行数量，不再另建固定物品类。9D仍只有当前NPC索引、目录tax、slot及q；当前目录行+可信profile共同约束，重复商品行不合并。
- maxCnt0有效上限1，806不能quantity>1。tax100可用严格整数 `base_price*q`，先检查u32溢出与余额；非100float等价未证，显式未开放，不阻塞普通路径。
- 复用T490已有AddMyPocketItem窄归档：单行完整q进入首个可容纳同ID堆，否则首空槽，不分散多个槽。不得借用仓库取出外层满包拒绝。目标由服务器实际85核实，85+BE双证、终态与恢复不重发沿T093/T095。
- 已核806可继续接provider；807/808有T090目录+T091静态依据，缺当前生成资格字段；T378出售profile不能证明5904–5910在购买目录或生成字段完整。给root明确的一次限定s_item字段查询及堆叠候选替代路径，不编造当前可买商品。
- 纯模型/provider/UI/HTTP建议参数、拒绝/未决/冲突/成功结果、当次身份/数量/报价/属性检查、真实移动/交易/单证恢复必要验收均已写清。随机/时效/非100/多行保留完整范围。

阅读复用：README商店、FEATURES E09、T066/T071/T091/T093/T095/T099/T101/T378/T092/T490；basic-shop/shop66-purchase-candidate/ordinary-shop-ui/inventory-split-merge；shop codec、pure purchase、实际purchase/session/provider、standalone接线与web/shop-ui。仅查现有仓库材料，没有执行历史研究工具、全反汇编或现服探针。

验证是文档交叉核对：生成字段与T092实际JSON对照，出售边界与T378实际JSON/provider对照，分配算法引用T490原字节归档，购买正常/partial覆盖分别以T099完成记录/T101未实跑记录为准。没有新交易/税率/随机/持久化验收；文档变更不重复生产回归。

落实用户重心：后续按玩家入口、服务器权威结果及相关异常闭环交付，已有可靠证据直接复用，不把阶段文档当审批节点。两个必要产物均在仓库文档，无仅留var或临时工作树的成果。本任务未创建分支或worktree；里程碑清理由root统一核查任务停止、成果已验收集成（含cherry-pick实际等价）、未提交/独有成果已归档后执行，保留活跃/未集成/用户/主集成/main，不改main推进或外推权限。
