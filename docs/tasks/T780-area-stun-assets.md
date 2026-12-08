# T780 · 原群体眩晕固定资源构建

任务：实现T779已确认ef150/ef161/ef411固定包，完成宽图全帧解码，严格按CONTRACTS最新T780–T781接口。共同基线由root分派给出。必读docs/research/t779-area-stun-presentation-scope.md、对应evidence、tools/build_stun_assets.py、stun_effect.py、fireball_effect.py、tests/assets中相邻测试。已确认原脚本及输入hash、声音相同；唯一未知是宽图解码后的全像素，必须检查完整payload、尺寸/记录数与像素。不可重新调查技能规则。

文件归属：tools/area_stun_effect.py、tools/build_area_stun_assets.py、tests/unit/test_area_stun_assets.py、tests/assets/test_area_stun_assets.py及本任务。允许在tools/fireball_effect.py加入显式维度上限参数（默认原512不变，只有固定ef411 wrapper按原SHA+资源名使用更宽上限），不得放宽旧profile。若不需要改共享parser则保持。输出仅自有worktree var/t780-build，不写root缓存。新tree无配置缓存，不当回归；客户端路径可从既有研究常量只读取得，禁止读取私密配置或联网。

交付：可审查提交、测试结果、构建产物manifest/hash和边界。测试需验证实际全部原帧/像素/INA、截断/越界和旧parser限额不变，按风险只跑相关，不全套。原件只读，禁止实服/API/SQL/Chrome/进程控制、修改公共接口或其它任务文件。root独占真实会话。完成停止，root核验后进入待验收。
