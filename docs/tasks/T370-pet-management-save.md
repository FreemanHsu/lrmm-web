# T370 — 宠物管理后最小只读保存核对

主库 `codex/1707-complete-client`。只修改本任务driver、纯模型、两份单测和本文，不改原T369工具、failed报告、共享helpers或原始状态。没有实服、18800、console、SQL、凭据、进程管理、运行journal或共享缓存操作；没有提交。原奖励UUID不重领，召唤、收回、卷轴消费不重跑。

## 固定输入与本轮范围

|输入|SHA256|
|---|---|
|`docs/evidence/t310-pet-pocket-swap-save-01.json`|`5e02ab1f23900ff0c4c782bb3237f63215f9fb5a41dd9dfdeb0aeadf55e9e991`|
|`docs/evidence/t359-pet-management-live-01/report.json`|`480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0`|
|`docs/evidence/t369-pet-management-reentry-live-01/report.json`|`81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b`|
|`docs/tasks/T373-pet-reentry-timer.md`|`e04017763f7bbb30ecb85a0a87e9f7d5bdc8f06140401de12b018dfefd55448f`|
|`docs/evidence/t373-root-static.json`|`fbb796f7ba08afe9f607cbf98c67b4555941e0813a8ca7096abc0c4eb9c20a94`|

最初的T370准备要求成功T369且720B全等，14项离线测试通过。随后**实际T369-01确实failed**：select阶段HarnessFailure，原工具73行完整资产比较失败。Root主审T373及原始二进制后授权本工具增加唯一固定失败桥；原始报告和旧工具保持不变，不将failed改成observed。

现driver只接受表中这一份真实T369 SHA，CLI仍明确输入实际路径/SHA，所有固定参考也读字节并核pin。该报告的`last_public`为完整真实ready入图快照，`last_owned_observation.public`除epoch在外层43之外逐字段相同；工具按这个真实schema比较，没有改写原public/raw。原请求恰login/select/cleanup logout，无资产动作。cleanup logout没有浏览器HTTP响应记录；以原完整自有三连接close43、offline44/retry0/world=null确认关闭，不虚构HTTP200或浏览器正常完成。

桥接结果明确：`server_reentry_observation=true`、`browser_reentry_completion=false`、`original_status='failed'`、`raw4B_explained_by_T373=true`、`full_720_bytes_equal=false`。当前public直接取原`last_public`，所有原raw/hash保持。

## 唯一四字节桥与SQL比较

双方六只120B先独立重解析并核全部冗余字段。只允许**槽0 offset96..99 恰 `20912e00→00000000`**，其余716B逐字节一致；所有已解析目标字段、其它五宠、背包、GP、技能、任务、位置及屏障保持。仅epoch、player.entity_id、pet generation作会话归一。不是一般时效豁免，错误值/槽/其他字节即拒绝；raw92..95不排除，SQL duration原值继续严格保持。

T373已证wire96不直接读取真实H+58，而来自封包局部对象；真实H+58另经独立数据库读写链。不能从wire96归零推断SQL last_check_time变0。本工具不查询该未选字段，也不声称已验证其保存或计时单位。

纯模型继续从固定T310已观测selected SQL重建历史规范行并重跑原schema/count/owner验证。目标SQL serial `7716366045677772802`来自原槽1，原SQL **HP121/MP35已经相同**。预期selected差异仍恰三处：

- 该serial的`hench_order: 1→0`。
- 该serial的`state: 1→0`。
- 口袋2物品8115的`count: 10→9`。

其它全部选定列保持：HP121/MP35、其它宠物2/3/4/5/19、各物品槽/数量/归属、金币0。不从当前值回填预期。已有public→SQL映射继续检查variant/state、HP/MP、resource/sex/level/exp、装备等；raw保存为原样，只在固定跨报告比较容纳上述已证明4B，不能通过改public骗检查。

T310→T359固定历史桥允许该目标地址、variant及96..99原始差异，卷轴只减1，其它资产保持；这不扩展新T369的唯一确切值约束。

## 查询与来源门禁

直接复用T310固定`QUERY_PLAN`及T250 `REMOTE`、192字节分片、内存凭据、连接归属与正常console logout。局部复制T310 `inspect_save`编排，仅替换纯模型调用及固定桥输入；单测逐字比对其余代码。固定九SELECT、发送前消费一次预算、表/schema先行、前后counts、20次offline与40次来源检查、180秒总期限、finally清空凭据不变。失败退出，不盲重发。

Root执行前须新核自有当前offline/close/loaded。本唯一历史链要求offline44/close43；当前transport.zone_connections=0不等于close.roles中的历史zone数量1，二者分别核对。CLI不能把旧offline42/close41当作当前事实。

源前后、完整历史Git blobs、loaded gateway inventory、实际静态HTTP响应哈希及当前源码冻结分开核。所有报告是root归属/loaded attestation，不是进程自证或互斥锁。读取运行journal或造私有snapshot均不发生。

完成到SQL观察仍限1800秒，运行中每次sample重核证据SHA及时间，未因failed桥放宽。原结束为`2026-12-07T08:48:55.645275+00:00`。超过时限直接拒绝，由root决定后续；不能自行降低时效或盲重登。

## Root运行方式

全部来源提交后由root独占运行。下列大写位置必须替换为root新核真实值。固定T369 SHA无需再造成功报告。输出沿用`var`下全新`.json`，拒绝覆盖；凭据文档只传路径，秘密不进argv/stdout/report。

```sh
python3 -B tools/check_pet_management_save.py --help
python3 -B tools/check_pet_management_save.py --print-source-digest
python3 -B tools/check_pet_management_save.py \
  --exclusive-root-lease --loaded-source-attested --read-only \
  --source-commit CURRENT_FULL_COMMIT --source-digest REVIEWED_CURRENT_DIGEST \
  --loaded-gateway-commit ATTESTED_LOADED_FULL_COMMIT \
  --reentry-report docs/evidence/t369-pet-management-reentry-live-01/report.json \
  --reentry-sha256 81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b \
  --expected-offline-epoch FRESH_OFFLINE_EPOCH --expected-close-epoch FRESH_CLOSE_EPOCH \
  --setup-doc EXISTING_PRIVATE_SETUP_DOC_PATH --output var/t370-save-01.json
```

Import/help/digest不连接服务。digest只读当前来源闭包及生成资产；本子任务没有执行真实digest，避免读取分派禁止的共享缓存。root须在提交后运行完整当前来源冻结，单测mock不替代该步骤。

## 离线验证及未验证范围

`python3 -B -m unittest discover -s tests/unit -p 'test_pet_management_save*.py' -v`：固定桥版本**20项/18.657秒全部通过**。

真实固定T359/T369报告的失败桥语义、ready公共资产、原raw、close与包计数门禁无mock通过。另真实只读本地Git核两份报告历史tracked blobs、完整loaded gateway inventory及静态响应envelope；生成资产在这次只复用原HTTP-body哈希attestation，未读取共享cache，未宣称当前完整来源已冻结。完整当前来源冻结仍由root提交后执行。

新测试覆盖固定SHA和T373参考反篡改、22类失败语义变异（测试内重钉SHA以进入更深门禁）、错误状态/失败阶段/行号、ready/epoch/owner/close/retry/额外请求、确切4B错值/错槽、六宠720字节逐项变化、该真实bridge下367数值单元逐项变化、SQL duration/HP/MP严格、原报告failed和原public不被修改。另保留原固定查询/全部采样/失败不重发/来源证据门禁/凭据清空/严格类型/输出防覆盖/1800秒边界测试。

SQL、HTTP、凭据执行均为明确合成mock；没有新实际查询结果。输出始终`partial_field_observation`：名字/base stats/race/max level公开映射、时效单位/自然流逝/完整wire映射、未选SQL字段含last_check_time、永久wire身份、保存队列原子性及崩溃耐久均未证明。既有SQL是历史观察，合成单测不是保存证据。

## 最终来源冻结与停写

|文件|SHA256|
|---|---|
|`tools/check_pet_management_save.py`|`54b22bb4ccc3fa27a7c49ca2c40f9ef0b17bdd84483a61e7fd493b329715cec4`|
|`tools/pet_management_save_model.py`|`5c5b1c76e1057268ecf001c4c3e450c544b242fd0fa36e80c158e083617a3553`|
|`tests/unit/test_pet_management_save_model.py`|`00b4c31116edc4afde8e886cf3224935a1de8581f7d56415ae3273adb4799838`|
|`tests/unit/test_pet_management_save_driver.py`|`a871faed77ce2ad7b8f3d5e31b2ed7330a2faf412371d65310a1f3959deb0153`|

本轮停止写入，交root主审、提交与当前来源冻结后独占查询。不修改任何旧报告或T369工具，不重复真实游戏操作。
