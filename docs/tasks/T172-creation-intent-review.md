# T172 · 纯创建意图有限独立复核

2026-12-07；分派基线 `6ba1487` 加 root 未提交的 `gateway/character_creation_intent.py`，T168 名称策略已冻结。只新增本任务单及 `tests/unit/test_character_creation_intent_review.py`，没有修改生产文件、原测试、Git、配置或生成缓存。

**有限离线复核通过，未发现需要生产修复的具体反例。** 结论仅覆盖纯意图的 27B 编码、名称策略调用边界、身份与结果状态；不表示已接线、已授权或已完成真实创建。05 00 与同连接 02 匹配均不构成数据库耐久保存证据。

## 依据与范围

已读 [创建研究](../research/character-creation.md)、[27/28B 边界](../research/creation-packet-width.md)、[T162](T162-character-creation-draft.md)、[T168](T168-character-name-policy.md)，以及实际 intent/draft/name_policy、原 intent 测试。补充核对被复用的 03/05 解析器和 02 完整字段验证器。

全部新测试为内存合成数据。未读取原客户端、词表源、镜像、账户、`var/t168-character-name-policy` 或其他生成缓存；没有 HTTP、网络、SQL、游戏连接、进程控制、真实 05 发送或 live 工具。root 的 T167 只读元数据检查未被本任务触碰或复验。

## 独立证据

新文件提供 14 项 unittest；使用 Python `-B` 禁止字节码缓存。

|检查|实际覆盖与结论|
|---|---|
|原 27B 正文|4 类型 × 每型 3 head × 3 slot × 11 名称长度，共 396 组；独立逐字段小端字节拼接作为 oracle，未复用生产 `struct.pack` 格式。验证 opcode、真实最终四属性、剩余点 0、u16 head、slot、固定 12B 名字区。短名尾部为新实现确定性零填充，满 12B 不增第 13B。|
|属性经济|模板基线刻意不同于历史实际模板，分配分别为 1/2/3/4；编码含基线的最终属性，不能误发增量。另测总预算 65535 分配到四项，无 16 位回绕或剩余点重写。|
|输入拒绝|未花完点数、失效草稿、伪造模型在名称验证前拒绝；请求身份覆盖严格内建 str、1/80 长度及非法边界。拒绝不改变草稿。|
|固定名称策略|正向编码/状态测试仅通过明确候选集合和 sentinel policy 的 seam，断言 validator 精确收到原名称与同一个 policy。实际未 patch 的生产入口对 9 类错误/绕构造器伪造策略逐一拒绝；纯数字候选也不能绕过。没有修改可信摘要或把合成策略宣称为生产策略。|
|上下文|旧 epoch/id、bool、float、字符串、int 子类、None 均不能 begin 或确认 pending 意图；拒绝无状态变更。旧 context 回复在解析前忽略；prepared 不消费 05/02。|
|未知与终态|全部 253 个未知 result、错 opcode、截断、多余字节及错误类型都拒绝并保持 pending；owner 随后 `finish_unconfirmed()` 永久锁存。0/1/2/未确认四终态均不能再次 begin，迟到成功、重复拒绝、坏包和 finish 都不能倒填。|
|02 旁证|pending/未确认/正常拒绝均不能被列表转为成功。仅 created_unverified 接受同 context 的完整有效列表，精确 slot/name/type 匹配；即使先有匹配行，后续坏行、重复槽、坏宠物/属性仍整表拒绝，旧 listed 值不变。新空列表仅撤去 listed，不改 created_unverified。|
|隔离|公开字典修改、源草稿后续分配/类型变化/失效不会篡改已构造 payload 或其他意图；payload 为不可变 bytes、属性无 setter。|

## 经济结果与 owner 接线边界

- `created_unverified` 只表示消费了当前纯模型接收的已知 05 00；`listed:true` 只表示最新有效 02 快照有对应 slot/name/type。列表没有验证该意图的 head、完整四属性、初始物品或资产耐久性，不能把两项联合解释为保存完成。
- `name_taken`、`slot_occupied` 是归档的正常数据库分支语义。T143 中查询错误与空结果混同、后续 SQL 返回值未逐条核验及目标槽遗留关联资产清理风险仍然存在；本状态机没有也不能消除此类经济风险。
- 模型只比较传入 epoch/selection_id，不持有活 client/phase/desired/Manager 连接，且 05 本身没有 request_id 回显。不同纯模型可以使用相同 context 或 request_id；同 context 的旧 05 无法由单个意图独立识别。因此唯一在途、请求锁、代际归属及跨操作旧回复隔离必须由 owner 完成。
- intent 是构造时快照，构造后修改或失效原 draft 不会撤销 prepared intent；`finish_unconfirmed()` 也只作用于 pending。owner 必须在发送前再次核当前会话与草稿有效性，并在取消/上下文变化时丢弃未发意图；不能仅使 draft 失效却继续 begin 旧快照。
- 未知/损坏的当前 05 抛 `ValueError` 后仍为 pending；owner 在异常、超时、断线或取消后必须明确调用 `finish_unconfirmed()`，不得无限挂起、自动新建意图重发、删除补偿或把关闭界面解释成未创建。纯模型只锁住同一对象的 begin，不提供全局重试防护。
- 最新目标槽与关联资产预检、明确创建授权、实际 27B 兼容、正常/拒绝/中断时真实行为、重新认证及独立保存核对仍未实测，本任务不为任何真实资产操作解锁。

上述是本层明确的 owner 责任和未接线边界，不是将离线 PASS 作为整个创建流程通过。

## 名称策略集成测试边界

默认 unit 不读取生成 policy 或原资源，因此本次**没有运行实际固定 policy 成功验证 → intent 构造的完整正向路径**。实际入口的伪造拒绝和 seam 调用验证不能替代此路径。T168 的真实资源策略测试是既有独立证据，本任务未重跑。

建议 root 在明确的 assets 回归中显式加载已生成且通过固定指纹校验的 policy：对选定安全合成 ASCII 候选构造 intent 并核固定 12B 区；对真实表中可放置于 2–12B 候选的命中项核意图拒绝。该回归不应隐式加入默认 unit，也无需联网或真实创建。

## 实际命令与结果

```sh
python3 -B -m unittest discover -s tests/unit -p test_character_creation_intent_review.py -v
PYTHONPATH=tests/unit python3 -B -m unittest test_character_creation_intent_review test_character_creation_intent test_character_creation_draft test_character_creation test_character_name_policy
```

第一条 14/14 PASS；第二条同一解释器合跑 71/71 PASS（独立复核 14、原 intent 12、draft 21、03/05 parser 15、name policy 9）。未执行全仓回归、原资源测试、浏览器或任何实服验收。

|核验文件|SHA-256|
|---|---|
|`gateway/character_creation_intent.py`|`e4d36c19b2185f493171754e4f2f8b2e9a64ab80fbc0c03de2d601b44b89fe25`|
|`gateway/character_creation_draft.py`|`79344a246048c093d016af82e89e555cdc29e179aa322ff31c3d51a28e29bcc7`|
|`gateway/character_name_policy.py`|`56be541430202dadc031278187e7d9e01ea714cd34e41346371d8ff92e021cd8`|
|`tests/unit/test_character_creation_intent_review.py`|`c194b393d16e902fc0e696f2d0c4d6a40ddaaea3ec2a54bf231933b471ebc0b7`|

交付后停止写入，待 root 主验收。
