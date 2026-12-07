# T584 独立只读事件捕获复核

基线462f400/T582实际失败，agent无写入、无实服/网络/Chrome/API/SQL/进程/配置/registry/cache。结论：纯内存复现两evaluate读清之间到达的vitals被删除，但lastSeen已前进；单次evaluate取走旧数组再置新数组保证迟到事件留在当前或下一批。root修原子DRAIN_EVENTS并加入Node执行该原函数的跨批测试，首次资产断言失败完整state/reference/pocket/event边界也保存，cleanup短等当前SSE后收集但采集失败不阻断归属关闭。

没有发现state/SSE额外撕裂：bridge state到json.dumps在首次await前，BD/6E归约到emit也无中途await；current_events上界正确。真实entry/before_attack可核；合成HP21/status0边界结合真实SSE通过，真实终态补一条明确合成HP16 vitals后通过。这是诊断，不冒充真实缺失事件；最初失败snapshot未保存，因此初因仍非完全证明。

潜在effects缺口另记：skill_effect_session更新player.effects并emit skill_effects，driver未订阅/归约会假失败；本次raw45=0、effects始终[]，非本次原因，不扩大当前任务。原审查agent已停工。
