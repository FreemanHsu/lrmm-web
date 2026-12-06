# T018 通用 NPC 单会话纯状态模块交付

基线 `a64cbdf`；独立 worktree `/Users/jun/.codex/worktrees/t018-dialog-state/lrmm-web`。
只读研究依据为主仓库 `docs/research/npc-dialog.md` 与既有 `gateway/npc.py`。

## 已实现

- `gateway/dialogs.py` 提供固定接口 `DialogSession.request/receive/close/expire/view`，初始化五项状态符合任务单。
- 请求使用协议编码器验证 NPC/choice，严格检查资源号、revision 和 ASCII 请求 ID；去重保留至多 256 个 ID、不驱逐，同 ID 同内容始终返回既有结果及 `False`。
- 新意图先清旧菜单并占据 pending；选择必须匹配当前 NPC、资源、revision，使用返回选项的唯一非零 ID，不能使用按钮位置或正文 ID。
- 匹配回复只记录 `received`，不宣称业务成功；完整保留解析菜单（含 count0）；错误 NPC、资源或无 pending 的回复不激活菜单。
- 本地关闭增加 revision，保留待回包锁；迟到匹配回复终结为 `closed`。超时终结为 `unconfirmed` 并设置 uncertain，在新 epoch 重建对象之前阻止新意图；旧 timeout 不影响新请求。
- 请求结果为 `request_id/npc/resource/choice/requested_revision/status`，终态保留这些字段。pending 是独立副本并含 `closed`；菜单通过 `view().dialog` 获取。所有返回对象与传入解析结果都通过深复制隔离，不暴露请求历史全集。

## 离线验证

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p 'test_dialogs.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests/unit -p 'test_npc.py' -v
git diff --cached --check
```

新增状态测试 17 项、相邻协议测试 19 项通过，共 36 项。覆盖严格类型、ID 边界、防重、防篡改重用、容量上限、返回分支选择、旧 revision、关闭后迟到回复、错误身份回复、旧 timeout、未知状态隔离与深复制。

## 有限边界

这是纯内存状态模块，没有 I/O、配置导入、缓存、实服验证或传输集成。只修改此交付单、`gateway/dialogs.py`、`tests/unit/test_dialogs.py`；没有修改 entry、standalone、UI、总状态或公共工作树。

策略白名单、可见实体/资源与距离校验、连接 epoch、锁、发送和超时调度仍由主 agent 接入；不写死任何 NPC 或允许分支，不提供自动重发。A7 无线上事务 ID，不能凭回复认定经济动作成功。parsed 参数按接口前提必须来自 `npc.npc_dialog`，模块不重复解析或修复任意输入。
