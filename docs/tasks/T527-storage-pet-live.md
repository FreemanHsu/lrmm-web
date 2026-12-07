# T527 有限真实 Chrome 宠物仓库验收工具

基线3152361；仅交付工具、离线测试和本文。agent不启动Chrome、不联网、不读注册表/缓存、不操作实服/SQL/进程。实测、验收、集成和里程碑清理由root统一完成。未宣称真实宠物存取或恢复成功。

入口 `python3 -B tools/check_storage_pet_live.py`。import、`--help`、`--print-source-digest`零网络；执行必须同时给 `--execute --exclusive-root-lease --fresh-start --expected-offline-epoch 134 --expected-zone-connections 0`、完整source commit/digest、loaded gateway commit、owner PID/cwd和fresh `var/t527-*`输出。源包括全部gateway Python、web JavaScript/HTML、实际依赖与本工具三文件，Git及loaded gateway树核对复用既有工具。实际HTTP字节另存SHA，PID/cwd/loaded来源仍为root独立证明。缺静态生成缓存不是本工具回归，不在agent侧补建。

最新完整游戏前像固定T517 `before_normal_close`及rootproof SHA，历史terminal offline134/retry1/close133单独留存。新进程须offline134/retry0/close null/零zone，不得混用旧129/131或T520纯SQL作游戏前像。slot2/1707120702，057[75,91]、GP9100、仓4199999900、12bag、六口袋宠、无装备任务，宠5 resource278/lv35/variant1。只允许自然主人MP变化；非目标五只宠完整原记录/版本、所有物品/金币/技能/任务保持。跨登录只排除本地宠物provenance及主人entity_id，所有raw120仍精确核对。

固定正常UI顺序：一次登录/选slot2；核完整当前资产及NPC84[72,82]/真实near16；正常仓库面板open08→宠物tab→宠5预览取消零POST且无数量输入→唯一新UUID存5→双证confirmed→明确新open08核库0→一次正常detail03核真实storage2/slot0→唯一新UUID取库0→双证confirmed/口袋5→新open08核空库→硬reload仅GET/SSE同连接收据→正常close/logout完整终态。全程无移动，复用既有真实移动验收；不补存100GP。不进行购库、金币、其他经济、复活、自动召回、重发或补偿。

严格预算：login1/select1/open3/pet2/detail1/local close1/own logout1（失败时可正常自有logout或select cancel一次）。任何未决、conflict、意外拒绝、异常原文或HTTP错误即终止后续经济动作，保存失败报告，允许自有退出。执行失败不复用旧输出目录，不以当前快照补旧ACK。

复用现有public `var/transition-packets.ndjson`，不截断、不修改；登录前冻结字节offset，之后只保留本epoch非认证67/91/F8，原行epoch/received_ms/data原文保存。存必须严格有序F80701外库0/内源1:5完整120B与9105；取必须真实670105记录与F8070000。详情独立F8070800/storage2/slot0并与源118非地址字节精确比较。92..99未知差异不忽略、不预测；首次差异保留原文并停止取回，由root做有界裁决，绝不自动补偿。正常报告包括完整各步state/public、前像、请求、收据、公开SSE、计数、HTTP SHA、Git/source/loaded证明、4图与清理结果；失败也先保存完整观测再判停。

`python3 -B -m unittest discover -s tests/unit -p test_storage_pet_live.py` 为离线边界测试。覆盖严格顺序/UUID预算、未知停止且仅own cleanup、当前字段与完整摘要、原双域及92..99变异、原像/非目标资产、历史terminal与fresh进程分离、无网入口/路径/日志offset和允许域。合成转移只检查driver，不能算真实功能完成。

待root实际验收：原服raw120差异和实际时序、normal Chrome UI、六F7预算与完整结束。硬reload不是断线重登；必要单证恢复和所选存档/SQL仍属于后续独立验收，不以本工具代替。若失败只剩宠物在库，保留现场并由root决定下一有界任务，不自动恢复布局。每里程碑验收集成后root先归档本树必要var证据和复现材料、核补丁等价与无独有未保存成果，再清理已停用任务树/分支，保留活跃/待验收/main/主集成，不推送。

离线交付验证：11项专项通过（0.204s首个通过轮次）；工具未执行联网模式，真实Chrome/实服/单证恢复/SQL均未在本任务运行。仅三新增文件，提交后停工等root验收；没有需归档的本树var产物。
