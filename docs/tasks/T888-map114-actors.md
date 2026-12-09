# T888 · 114实际可见四种怪物原图接入

目标：T881 actual03真实地图114出现kind4 resources385/386/418/423，当前默认gameplay资源未包含，正常页仍临时标记。直接沿现已核monster.sct→mh AN/INA路径补四资源原静止/移动/攻击/受击/死亡图集，不重新研究完整图像框架。共同基线为本task提交（分派给全hash）。

必读README/CURRENT、CONTRACTS资源及现tools/build_gameplay_assets.py、tests/assets/test_forest_actor_assets.py、evidence/t881-area-damage-actual03/report.json相关steps/entities即可，不输出全report。必读实际适用AGENTS。输入原只读client-test/猎人mm客户端、现解码器/原monster.sct已核sha；自行核四资源sprite/sourceSHA、动作/方向/INA事件及SCT附加effect字段，若特殊层或附加效果不能静默称完整支持。

范围仅tools/build_gameplay_assets.py、tests/assets/test_map114_actor_assets.py、本task（必要有界研究记录docs/research/t888-map114-actors.md），独立树var/t888构建/报告。不改通用renderer/decoder/配置/主缓存/其他agent文件；不改原资料，无实服/API/SQL/Chrome/账号/进程权限。已有builder输出配置可显式自树路径，自己构建不影响T885/886。

输出：四个新默认资源及固定来源/映射pins，复用既有按需加载；每动作/方向帧引用全核、透明/翻转/INA事件保留语义，无伪造动作时长。当前builder支持即可实施，遇不支持层先给root具体事实且保留欠项，不用阻塞其他可支持资源。资源专项与原forest回归，真实隔离构建检查全部引用，报告源与输出hash/独有var。提交本地分支后停止，root审查集成/正常Chrome；静态资源不称Windows或运行新实测。

## 子任务交付 · 2026-12-09

已补MAP114_ACTORS=(385,386,418,423)默认选择、精确SCT与8源pins；不改解码器/渲染器。真实隔离build完成，192 clips/2656帧引用/936 textures逐像素与镜像/透明核对通过，新4+旧forest3专项共7通过（22.854秒）。首轮测试唯一纹理总量假设错误1024→936已修正并保留原failed日志，不是产品像素失败。

385/mh523 SCT附加effect810仍未接，原INA事件只审计不播放；通用50ms每步不声称原战斗速度。普通页/实地图/Windows未新验。具体来源、事件、输出hash及复现见[有限核对](../research/t888-map114-actors.md)。

独有材料仅本树var/t888（build全部输出、build.log、tests.log、tests-failed-count-assumption.log、artifact-sha256.json），root清理前归档；无实服/API/SQL/Chrome/网络操作，无原资源/配置/主缓存写入。本地提交后停止等待root集成。

root审查集成94f331cc→e55b8fb8，主缓存四原图/pack与隔离输出逐字节相等，原36演员pack/图集及catalog/items保持。正常Chrome159.0.8154.58七项/3.339秒通过，四资源×六基础动作及代表方向均由sprite返回true，无fallback、状态写入或请求。root已目检静止/攻击两图；仅历史身份的合成位置/姿态，不称新实服或Windows。原build/通过日志/首轮错误计数failed/源输出hash、root比较及Chrome已归档evidence/t888-map114-art。

T887/T888有限里程碑后T885/T886/T888三树均停止/干净/精确补丁集成，20项独有var已归档，bundle核后清理三树/临时分支/附件。保留main/主集成；见evidence/t887-milestone-cleanup.json。385附加810/INA声音/原战斗速度仍欠。
