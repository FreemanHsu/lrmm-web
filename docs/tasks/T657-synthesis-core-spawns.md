# T657：合成核心伙伴的有限刷怪配置

基线2e80bfc，隔离分支codex/t657-synthesis-core-spawns。仅新工具`tools/check_synthesis_core_spawns.py`、专项和本文；纯离线交付，root唯一实际SQL/API/游戏/Chrome/进程/配置/凭据/共享缓存操作者。本任务未执行实服查询。目标是将T655已经证实的九种可配伙伴映射为候选map+layer，交root沿既有XMP、寻路及真实客户端继续自然取得核心，不重启地图盘点。

## 固定范围与保留值

固定资源21/29/77/101/195/213/249/258/272，来源为`docs/evidence/t655-root-verification-01.json`九条配方及生产`gateway/pet_synthesis_recipes.py`；无用户SQL/地图/资源参数，不查询名字、账号、完整行、核心概率或其他怪物属性。优先路线由root结合实际地图决定，不猜map。

复用T347已知`s_mob.idx/monster_type`、六组`zone_idx0..5/birth_zone_layernum0..5/appear_rate0..5`与`s_zone.idx/mob_able`。每次单console五SELECT依次为：S_Data两BASE TABLE身份；22个固定名字字段metadata；九资源mob行（LIMIT65，最多64）；仅这些资源六组引用的zone数字行（LIMIT385，最多384）；表身份复核。第一帧和metadata必须通过才派发数据；不复查T655 s_mix/s_monster配置。相关zone通过固定EXISTS投影筛选，不获取全表输出；zone重复不DISTINCT隐藏。64×6给出384相关zone上限，385是异常哨兵。

所有过滤/匹配先严格ASCII整数字词法检查再DECIMAL(20,0)转换，不使用varchar与数字隐式比较。支持signed64至unsigned64整数域；正数1..20位、负数符号后1..19位，长度/二进制最大值约束先于转换；拒绝空串、空白、加号、小数、指数、非ASCII数字、尾随字符。前导零允许且受总位数约束。SQL NULL或不合法/超界词法输出literal NULL，明确不能由本数字投影区分两者，绝不补0或发出未知源字符串。

每个选中mob完整保留六组，即使map/layer/rate为0、负数、NULL或其他未知值。mob idx须为已知唯一数字；资源仅九种。区域mob_able保留原数字或NULL，不假定它只在0/1域，不按启用或appear_rate筛组。`candidate_groups`逐组输出资源/mob_idx/group/map/layer/appear_rate/zone_present/mob_able；`resources_without_mob_rows`、`missing_zone_rows`、`unknown_group_fields`如实记录缺失。缺失不是runtime不存在，zone_present=false和存在但enabled=NULL不同。统计/推荐不替代原数字行。

每帧先保存原数字/NULL行再校验；65/385哨兵、重复身份、未知metadata、不完整帧或漂移失败，保留provisional且停止后续查询，不截断成功、不重试。五条SELECT非原子快照，末尾只复核两表身份，不声称配置值在执行期间完全不变。`runtime_spawns_verified/core_drop_probability_verified`固定false；没有已加载区域、实际实体、碰撞路线、可安全战斗、自然核心/性别或概率结论。

## root执行

沿T610现代数字/NULL帧和T655逐条许可、正常logout、最终漂移保护；不运行T347旧要求活跃网关入口。显式正常offline270/retry1/last_close269及三角色complete，offline文件和root lease SHA冻结。lease必需owner=root/status=active/character=1707120702/slot=2/serial字符串7716523971272904706/source_commit/offline_epoch270/offline_retry1/offline_state_sha256/gateway_stopped=true/account_ref="configured test account (not emitted)"/purpose含T657/expected_end非空。这里不需要schema_report或mode字段。

```text
python3 -B tools/check_synthesis_core_spawns.py --print-source-digest
python3 -B tools/check_synthesis_core_spawns.py
  --preflight-only --read-only --exclusive-root-lease --gateway-stopped
  --source-commit <当前冻结完整HEAD> --source-digest <当前digest>
  --offline-state <正常offline270文件> --offline-state-sha256 <sha> --offline-epoch 270
  --root-lease <本次独占lease> --root-lease-sha256 <sha>
  --setup-doc <root指定路径> --output <新var/t657-*/report.json>
```

root现场检查唯一操作权、网关/游戏停止后只将preflight-only替为execute-fixed-queries。help/digest/preflight无网络、凭据内容、registry或输出创建。实际每条派发前及最终检查当前完整HEAD/全部源字节/原输入SHA与registry270 ready稳定，全部5帧和正常退出后才非provisional。lease/停止声明不是锁；失败或未知logout留root处理，无自动再派发。

## 离线验证与里程碑清理

专项使用合成数字/NULL帧和fake console；SQLite语法适配只验证筛选/词法语义，不声称MySQL或实服已测。没有读取凭据、实际配置、共享缓存或registry。`python3 -B -W error -m unittest discover -s tests/unit -p test_synthesis_core_spawns.py -v`首次10项0.171s全部通过，无skip；覆盖固定范围/metadata早停、完整六组及0/负值/NULL/禁用保留、缺失资源/区域、65/385哨兵、重复/无关行、严格词法SQL筛选、单console正常退出、未知退出/帧错误/最终漂移、offline/lease门禁和preflight零外部访问。实际导入闭包和全部源指纹、离线digest通过。SQL仅将原字段先投影为短文本别名，减少分片长度而不改变词法或范围判断；最终同专项10项0.183s全过。五条SQL字节数260/2632/10444/4706/260，未放宽任何transport上限；`git diff --check`通过。

交付后停止；root验收集成后核完整补丁等价/实际集成记录与无独有未保存成果，先归档必要证据/var/可复现材料及bundle，再清本任务worktree和临时分支。保留活跃/待验/未集成果、用户分支、main和主集成；不改历史、不推送。本树没有独有var产物，不将查询工具准备当玩家合成功能已完成。

## root实际验收
dbce200→643aadc；冻结643aadccd3d5595331e3cf2d9151d96225fe68bd实际五SELECT正常退出，11mob/7zone/47源码及原数字行经tools/review_synthesis_core_spawns.py独核，见evidence/t657-synthesis-core-spawns-01.json及t657-root-verification-01.json。resource21唯一map023/layer1/rate20，mob_able1；其余伙伴在006/025/002/238/050/183，完整六组保留，0未使用引用对应无zone0不视为缺实际地图。root选择已有023路线与21，不扩006研究。SQLlease已释放，无游戏/资产改变。10专项0.123s通过；新默认643aadc的5389项+JS/缓存检查通过。真实出现、核心性别及合成仍待。
