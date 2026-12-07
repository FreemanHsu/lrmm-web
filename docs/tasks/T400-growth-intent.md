# T400：角色单点成长纯意图模型

2026-12-07；基线 `3256d99`；分支 `codex/t400-growth-intent`。仅新增 `gateway/growth_intent.py`、`tests/unit/test_growth_intent.py` 和本文。复用 T399/T396 原版字段与协议依据，未重复研究、访问网络/浏览器/SQL/凭据/进程/缓存或执行实服操作；没有修改公共接线。

## 交付与接口

`growth_request(attribute)` 仅接受严格字符串 `power/quick/accuracy/luck`，分别编码固定三字节 `BB 03 01..04`；不提供任意 source/index/count。`GrowthIntent(request_id, attribute, expected, *, sequence)` 通过只读 `payload` 属性提供该正文。request_id 沿现有请求规范为1–80字符 `[A-Za-z0-9_-]`。

expected 必须精确含 `level/free_points/stats`：level 与 free_points 为1..65535严格整数，stats 为14项0..65535严格整数的列表；bool、浮点、字符串数值、缺项/多项均拒绝。sequence 为0..2^53−1严格整数。构造冻结完整前像，public 每次深拷贝，正文为不可变 bytes。

`observe(body, *, sequence, level)` 仅处理大于当前观察 floor 的完整33字节本人 BC03。未知包/BD/66和其他actor BC不提供加点凭据，不更新floor；它们的归属和解析仍由原世界投影负责。旧序号在解析前忽略。当前 BC03 的长度/等级不合法抛 ValueError，全部校验完成才记录后像及推进floor，没有部分状态更新。

合法 BC03 使用原14*u16LE stats、u16LE自由点、u8 budget，public 的 observed 精确为 `{stats,free_points,budget}`。同等级下自由点 P→P−1确认，P不变继续pending，其它自由点变化或等级变化conflict；即使实际所选属性不变、下降或多个派生值变化，也不伪造“恰好+1”前提。同值 BC 仍保存完整后像并推进floor，重复/乱序包不能补证。

`finish(status='unconfirmed')` 默认将pending结束为unconfirmed，沿既有设备模型允许调用方在已发现归属/资产连续性冲突时显式传 `conflict`，不允许强制confirmed/rejected。所有终态都锁定，后来的合法包、畸形输入或finish不能降级或补成成功。public 精确为 `{kind:'allocate_stat',request_id,attribute,expected,status,observed}`，没有额外推测值。

## 验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_growth_intent.py -v
```

14项测试通过，独立用struct构建原33字节BC布局，不调用生产解析函数生成预期；非零非对称u16、0/65535和budget验证端序及边界。覆盖四枚举、非法参数、每个stats字段严格类型、输入/输出深拷贝、未变化/改变派生值、错误actor、BD/66不确认、旧序号/重复、所有当前BC截断位置/尾随字节、无部分状态、等级变化、其它点差、默认unknown和各终态稳定性。所有回包均为离线合成；没有实服加点、保存、恢复或浏览器通过声明。未运行全局回归/资源缓存核验，符合本任务的有限纯模型范围。

## 接线边界

session/root继续负责最新expected匹配、当前角色/epoch/client/world/entry身份、实际写锁、序列化动作和逐包等级/资产连续性检查、真实ready/alive门禁、唯一发送/请求ID去重、超时与断线恢复。这里不能仅凭合法BC03唯一归因并发成长；并发来源必须由session判冲突。新66只是重同步，不能倒填旧事务成功；unknown不得自动重发、补点或回滚。

已交付后由root验收集成，再按里程碑清理规则核查补丁等价及工作树无未保存成果后清理。本文、代码和测试均可从提交恢复；本任务不生成仅留在var的材料。
