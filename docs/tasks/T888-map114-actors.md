# T888 · 114实际可见四种怪物原图接入

目标：T881 actual03真实地图114出现kind4 resources385/386/418/423，当前默认gameplay资源未包含，正常页仍临时标记。直接沿现已核monster.sct→mh AN/INA路径补四资源原静止/移动/攻击/受击/死亡图集，不重新研究完整图像框架。共同基线为本task提交（分派给全hash）。

必读README/CURRENT、CONTRACTS资源及现tools/build_gameplay_assets.py、tests/assets/test_forest_actor_assets.py、evidence/t881-area-damage-actual03/report.json相关steps/entities即可，不输出全report。必读实际适用AGENTS。输入原只读client-test/猎人mm客户端、现解码器/原monster.sct已核sha；自行核四资源sprite/sourceSHA、动作/方向/INA事件及SCT附加effect字段，若特殊层或附加效果不能静默称完整支持。

范围仅tools/build_gameplay_assets.py、tests/assets/test_map114_actor_assets.py、本task（必要有界研究记录docs/research/t888-map114-actors.md），独立树var/t888构建/报告。不改通用renderer/decoder/配置/主缓存/其他agent文件；不改原资料，无实服/API/SQL/Chrome/账号/进程权限。已有builder输出配置可显式自树路径，自己构建不影响T885/886。

输出：四个新默认资源及固定来源/映射pins，复用既有按需加载；每动作/方向帧引用全核、透明/翻转/INA事件保留语义，无伪造动作时长。当前builder支持即可实施，遇不支持层先给root具体事实且保留欠项，不用阻塞其他可支持资源。资源专项与原forest回归，真实隔离构建检查全部引用，报告源与输出hash/独有var。提交本地分支后停止，root审查集成/正常Chrome；静态资源不称Windows或运行新实测。
