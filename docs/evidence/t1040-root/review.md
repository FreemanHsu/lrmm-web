# T1040 root有限复审

结论：在纯状态模型交付范围内，未发现阻断问题。审查commit `37415516c56c85ba607bf20672253b8e21ba08dc`，树 `/Users/jun/.codex/worktrees/t1040/lrmm-web`；结束时HEAD一致、树干净、三份交付文件与commit无差异。本次只读主库T1035合同、树内任务/模型/测试及直接依赖codec，未改源码、未网络/实服/服务操作，只写本文。

## 关键核对

- **固定请求与一次写许可。** handoff_request只构造严格NPC索引0..63的A6 choice1，复用npc_request的非bool整数门；不接受任意choice/resource参数。TreeHandoffIntent的mark_write_started仅pending且未may_have_sent时返回True，先登记水位和may_have_sent；第二次或终态不给许可。模型没有发送器，因此“一次write”准确含义是本对象最多一次本地写预约，实际网络发送和耐久记录仍由宿主实施。
- **序列水位。** 初始/写门/观察序列严格int、0..2^53−1；实际write marker不得低于已观察水位。写前所有新序列只推进水位、无证据；同序列写后无法回填。旧序列与重复包忽略；非A7、合法错NPC A7也推进水位，不能再拿较旧同NPC包确认。marker应在真实write gate同步调用，不能在排队前过早授予。
- **精确回复。** 写后新序列A7先经完整长度/结构/GB18030严格校验，再核NPC，最后完整bytes等于T1035原89B单项id0正文才reply_observed。不是关键词/首项/显示解码相等匹配；尾字节、不同id、多item、重复id、空菜单均不能成为该成功证据。其它合法同NPC正文终态unexpected_reply，只输出文本，不返回可点击options或分支ID。
- **未知隐藏值。** pending、reply_observed、unexpected_reply、unconfirmed、cancelled一律hidden_count=None、hidden_write_verified=False、persistence_verified=False。原Lua的AddSwitchCount返回未经检查，A7不携带count/保存ACK，模型没有把正文观察提升为隐藏写或保存确认。公开42/43/66/68等不能单独提供交接证据。
- **cancel/finish终态。** cancel仅write之前本地生效，may_have_sent保持False，不构造choice0。write之后cancel抛错且不改变状态；finish只允许unconfirmed，不接受人为指定reply_observed/confirmed/rejected。四种终态稳定，迟到包、重复包、finish/cancel不回滚或补证，后续marker不授予第二次写。may_have_sent不会被finish清除。
- **原子解析与副本。** fresh畸形A7/非法编码抛ValueError，原收据和内部水位不变；宿主须立即finish未决，不能捕获后继续追认。这是明确的调用合同，非模型自动恢复能力。public深拷贝，输入bytearray后改、外部修改observed/texts不会影响内部证据。

## 宿主接入边界

此模块未绑定epoch/client/entry/角色/NPC代际/完整资产/位置/独占A7通道，也不承担跨对象或重启去重。文档明确把这些交给宿主，符合本次纯模型范围。后续接入必须先核fresh公开任务2 state2及完整范围门、耐久记录may_have_sent，在实际write前和每次observe前检查当前归属/连续性；失败先封未决。恢复43或换epoch不能沿用pending对象、不能自动重新choice1。相同NPC旧连接迟到A7即使文字精确，也不能仅凭本地新序列被宿主转成新回复。

合法错NPC回复不授予证据；畸形错NPC A7会因公共parser/编码失败而抛错，属于文档已规定的保守未决边界，不是错误接受。不可用“只关心同NPC”为由吞掉解析错误继续等待成功。

普通open保护、共享session、路由、耐久记录和正常页面均未接入/改变；此次通过不是可玩验收，不证明隐藏进度已写入或保存，也不开放任务3/NPC262。

## 实际离线验证

独立运行 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_quest_handoff.py -v`：23项通过，0.003秒。覆盖T1035 A6/89B A7与SHA向量、严格字段/边界、实际write水位、写前回放/错NPC/重复序、全部89种截断、1000B parser边界、非法GB18030与合法U+FFFD、其它菜单、未知值、cancel/finish稳定及深拷贝。

未重复交付方60项直接依赖回归，未运行默认全套或浏览器。合成向量只是原文静态构造，不是实际收发包。
