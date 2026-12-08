# T781 · 多目标群体眩晕原成功表现

任务：按CONTRACTS最新T780–T781固定schema/API实现web/area-stun-presentation.js与tests/js/area-stun-presentation.test.js，更新本task。基线由root给出。必读T779研究/evidence、web/monster-stun-presentation.js、相邻单体与低级火球JS测试；业务真实MP/95/45已在T774通过，不能重做协议、UI、会话或原理研究。

必须保留多实例、95行序、每行完整key/resource/generation/actor、请求/context隔离、中心单独pass4、850ms→3900ms链/前11步隐藏、每对象92/93各实际创建一次、pass4双timer1000ms；声音迟到清理/销毁。严格固定包校验，行14/未知/空名单/未归属不伪装成功。不要伪造monster_stun操作喂旧类，不修改旧类或渲染主文件。root负责index/world-player/build脚本及共享缓存接线。

独立worktree，禁止读取私密配置/联网/实服/API/SQL/Chrome/进程控制或修改其它文件。T780并行生成包，先用明确合成fixture验证生命周期（注明不是资源通过），可通过环境变量读取root稍后提供的真实pack；不能把缺缓存判为回归或生成伪原图。完成标准：可审查提交，关键多目标/两pass/音频/代际/空名单测试与未验证边界，完成后停止。
