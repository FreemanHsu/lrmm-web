# T1040 · 神树后续交接纯状态模型

2026-12-10；隔离分支 `codex/t1040-tree-handoff-model`，基线 `1880cbf8`。
仅实施 `gateway/quest_handoff.py`、对应 unit test 与本记录；独占日志目录
`var/t1040`。主库与原资料只读；不接网络、HTTP、SSH、SQL、服务、共享缓存、
配置或任何角色操作，不修改现有 session、普通 NPC/任务策略、页面或默认脚本。

## 依据与范围

已核适用 `/Users/jun/.codex/AGENTS.md`，工作树及 gateway/tests/docs 子目录无另加
AGENTS.md。已读 CURRENT、T1035 全文、CONTRACTS 当前任务2与通用 NPC 规则，
现有 quest_action、quest_action_profile、quest_action_session 与 npc 编解码。
NPC251/017 的 choice1 是可能累加隐藏 switch10 的写操作；公开任务2完成仅为产品门，
不能证明隐藏61/1001/9前件。Lua不核写返回，A7不含隐藏值或保存 ACK。
普通 open 保护保持；没有任务3/NPC262扩展或当前部署许可结论。

## 已实现接口与宿主责任

固定 NPC_RESOURCE=251、CHOICE=1、MAP='017' 与 T1035 原正文。
`handoff_request(npc)` 复用现有 `npc_request`，只构造 choice1。
`TreeHandoffIntent(request_id, *, npc, sequence)` 冻结意图与初始 RX 水位；
`mark_write_started(*, sequence)` 仅首次允许且设置 `may_have_sent`、实际写 RX 水位。
`observe(body, *, sequence)` 仅认写后新水位 A7；精确结构与原正文终态
`reply_observed`，同NPC其它合法回复终态 `unexpected_reply`，仅保留文本，不开放选项。
`finish()` 封 `unconfirmed`；`cancel()` 仅未发送本地取消，绝不构造 choice0。
`public()` 深拷贝；所有终态稳定，不重发、不回填隐藏结果。

公开收据固定 `kind='quest_handoff'`、`quest=2`、`resource=251`、`choice=1`；
另有 request_id、npc、status、may_have_sent、initial_sequence、write_sequence、observed。
初始 status=pending、write_sequence/observed=null。实际写标记仅第一次返回 True；
第二次或终态返回 False，不授予新发送。marker 水位严格 int 非 bool，0..2^53-1，
首次不能低于本对象已见 RX。构造时 npc 复用既有 encoder 的严格 int/0..63 门。
request_id 为严格 str、1..80 个 ASCII 字母/数字/下划线/横线；不接任意 choice、
resource、skill、expected 等泛化参数。

每次接纳新水位观测（包括写前、非A7、错NPC）均推进内部 RX 水位；写前包没有证据，
其相同序号在写后仍不能补证。public 冻结初始水位及实际写水位，不把这些本地序号
当成服务器事务ID。fresh 畸形/编码无效A7抛 ValueError，原收据和内部水位保持，
由宿主立即 finish 未决；该原子解析行为不能作为忽略坏包后继续追认的许可。

`observed={sequence,texts:[原各item文本]}`；没有 items、options 或原分支ID，
因此空菜单/重复ID/多正文/其它合法菜单仅成为 unexpected_reply，不能开放选择。
精确回复比较完整 A7 字节（NPC、count=1、id=0、GB18030 原正文、NUL、无尾部）。
复用 npc_dialog 的结构/长度上限与各item严格编码检查；与现 parser 无接口冲突，
未修改其宽容显示行为。finish 仅接受 unconfirmed；写后 cancel 抛 ValueError，
不会改成已撤销或清掉 may_have_sent。已封终态忽略迟到观察/finish/cancel，保持收据。

宿主负责当前 epoch/client/entry/角色/完整资产/可见NPC资源及代次、公开任务2完整完成态、
位置/距离、共享唯一 A7 pending 和真正 write gate。写前应先耐久记录 may_have_sent 意图，
纯对象不承诺跨重启去重；新快照不补 ACK，不可凭恢复公开完成态自动重发。
畸形或编码无效的 fresh A7 不提供证据，宿主须封未决；错 NPC、旧序、写前包不能确认。
所有结果保持 `hidden_count=null`、`hidden_write_verified=false`、
`persistence_verified=false`。

## 有限验证与交付状态

只运行 T1040 新单测及直接依赖的有限回归。T1035 a603000100 与89B A7均为原文字
离线构造向量，不是实际收发包。覆盖严格类型与边界、写前/旧序/错NPC、精确全文及
多item/重复ID、编码/畸形、其它合法菜单、未知结果、终态隔离、public深拷贝。

- `python3 -m unittest discover -s tests/unit -p test_quest_handoff.py -v`：
  23项通过；日志 `var/t1040/unit-handoff.log`。含全部89种截断长度子用例、
  1000B parser上界、布尔/类型子类/越界、水位重放、写后取消、四终态稳定和深拷贝。
- `PYTHONPATH=tests/unit python3 -m unittest test_npc test_quest_action test_quest_consumption -v`：
  60项通过；日志 `var/t1040/unit-related.log`。未运行默认整套或任何服务。
- `git diff --check` 通过。提交仅上述三个新文件，未改已有产品路径或公共文档。

第一次创建 `var/t1040` 日志目录被默认文件系统沙箱拒绝，测试并未启动；之后仅对
已授权的本隔离树请求工具级提升，创建日志并完成以上离线检查。没有自动审批拒绝、
网络访问或服务操作。原拒绝仅为日志目录写权限，不记成测试失败或产品缺陷。

交付待 root 审查与后续 host/耐久记录/页面集成；本模块未在运行入口导入，
普通 open 保护不变。不是可玩验收，不证明隐藏进度写成功或保存成功。
