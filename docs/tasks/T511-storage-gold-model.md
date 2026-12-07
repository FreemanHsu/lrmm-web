# T511 仓库金币 codec / state / 双证模型

2026-12-08；基线 `a9b1cd2`；任务树 `/Users/jun/.codex/worktrees/t511/lrmm-web`，分支 `codex/t511-storage-gold-model`。依据 T509 冻结原件证据及 CONTRACTS 的 T511 接口实施；不联网、不使用账号/API/SQL，不启动进程/改缓存/原资料。仅离线合成包与纯模型验证，不代表实服成功或保存。

## 实施结果

- `storage_gold_request(npc, action, amount)` 恰8B：F7 npc 0A action u32LE；NPC 0..63、action1/2、金额1..4200000000均严格int，bool/浮点/字符串不转换。合法数额不因源不足或目标超限而在模型拒绝创建。
- `storage_event` 新增恰7B F8 0B 01，返回 `{action:11,kind:'gold_update',mode:1,stored_gold:<u32>}`。保留完整u32原值；超经济上限由意图判冲突，不在codec丢失真实观察。0B其它mode、缺尾/多尾拒绝。F8 05 09保持 `item_refusal` 分类及 `raw_result`，由会话的唯一经济操作归属。root明确批准同步旧codec测试的合法09集合；未知邻近mode与全长保护仍保留。
- `StorageState` 仅在当前epoch/generation且complete目录接纳gold_update：覆盖绝对stored_gold、revision加一，不改items/pets/item_details。未开、失效、关闭、断线目录不由单余额包创建或恢复。此层只接已经codec验证的事件，不充经济ACK。
- `StorageGoldTransfer(request_id,direction,amount,gold,stored_gold,barrier)` 按冻结接口提供observe_gold/observe_reply/finish/public。两余额各0..42亿，总额使用Python整数支持84亿；可行前像精确计算两域结果，不可行两expected_after为null、transfer_possible=false，仍等待原服拒绝。目的超限优先源不足。

## 接线约束与终态

公共冻结字段全部保留，额外公开只读 `reason`（正常pending/confirmed为null，异常有具体原因）。其中拒绝2与创建时已购目录前提矛盾，保守 `conflict/warehouse_ownership_changed`，必须恢复，不视为成功。3只符合存入目标超限、4只符合取回目标超限、9仅在目的未超限且源不足时 `rejected`；错误方向、优先级或前像矛盾为 `conflict/refusal_baseline_mismatch`。未知共享拒绝保留raw_result并 `unconfirmed/unrecognized_gold_refusal`；任一已锁存成功域后再拒绝为 `conflict/refusal_after_gold_change`。

两个实际、匹配、发送屏障后的权威观察才confirmed；支持两域观察的任一调用顺序，不把原服务端BE→F8队列顺序当持久化ACK。BE同前像不提供证据；已证后回退/二次变动冲突。F8/0B/01是显式成功域，错误/未变化库金或不可行意图收到此包均冲突。重复同域不能补另一域，同一/旧接收序号不推进；所有终态锁定，迟到/畸形包不覆盖。新输入格式异常原子抛ValueError且不消耗序号；调用方须恢复，不得吞掉异常继续认成功。

`finish` 只接受unconfirmed/conflict，不能本地制造confirmed/rejected、退款或重发。模型不改world、不提供网络或定时器。root会话负责当前身份、已购完整目录、完整非目标资产连续性、唯一全共享经济锁、实际发送屏障及真实包归属。恢复66/68/08/GET快照永不喂作旧意图成功证据；旧单域终态保持unconfirmed/prior_session，由现行会话规则保护。

## 有限验证

命令：`PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_gold test_storage_codec test_storage_state test_storage_purchase`。

45项通过；金币新增12项覆盖严格请求/消息长度与未知mode、bool等错误类型、两方向和两观察顺序、源正好用尽/目标正好上限、42亿整笔/84亿总额、目的超限优先不足、不可行成功冲突、单域/重复/旧序号/迟到、错误余额/回退/二次变化、拒绝方向及条件/单域后拒绝、原子输入和终态锁定、目录身份/完整性/物品宠物保持。复用旧仓库codec/state/purchase回归；未跑全套。`git diff --check`通过。

未实服边界：没有真实金币存取/拒绝、网页入口、BE/F8分离切断、重入当前两余额核对、SQL保存或部署身份声明；由root后续完整功能接线和唯一实服权限完成，不因纯模型测试替代这些验证。

## 交付与里程碑清理

本任务提交后停写，等待root验收与集成；所有必要成果在提交文件中，没有仅在子树var的独有必要产物。root在当前里程碑验收后核停止使用、实际集成或补丁等价、tracked/untracked/ignored及证据归档后再清理此树和临时分支，不删除活跃/待验或用户/main/当前主集成分支，不推送。
