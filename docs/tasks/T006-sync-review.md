# T006 · 事件恢复与经济请求隔离复核

状态：交付待验收；执行者：短期独立复核 agent；基线 b7480d0 + 主 agent T005 未提交集成；日期：2026-12-06。

只写 `docs/research/sync-review.md` 与本任务记录。没有改业务代码/缓存/配置、分支或提交；没有实服操作。

交付：[独立复核报告](../research/sync-review.md)。确定三个问题：

- R1 / P1：SSE onerror 之后旧异步 sync 恢复 ready。主 agent 已修，离线同一时序复测通过。
- R2 / P1：epoch 检查早于 request_lock，排队请求换代后仍能执行。主 agent 已修；真实 API 方法的离线锁时序复测拒绝旧请求、零发包。
- R3 / P2：全量状态获取失败后 SSE 仍在线，initialized=false 永久缓冲，无自动恢复。主 agent 已修；独立复测失败后自动恢复、只登录一次、连续失败6次后停止并关闭流。

T004 哨兵实际关闭 HTTP writer、仅移除慢监听者已离线确认；正常快照水位去重与新事件消费通过。真实浏览器 EventSource 和实服资产结果未验。本任务不等待整个实现；后续主 agent 的修复与验收需独立补充，不把本次离线复核当实服通过。
