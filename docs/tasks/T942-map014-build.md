# T942 · 下一普通地图014有限接入

共同基线为建树HEAD。已有11图包括006；T924普通出口前沿仍含014/160/161，本任务只接014（若证据发现特殊格式阻塞则精确记录后停止，不全地图调查）。root当前推进9正常实服；你的隔离工作不得影响产品冻结/共享缓存/当前角色。

必读CURRENT/CONTRACTS、T924 research及source.json、T925 task/source证据与tools/record_t925_map006_evidence.py、tools/build_world.py/map_registered_regions.py/map-registered-regions.json/build_playable_maps.py及tests/assets/test_map006_export.py/同类注册测试。原资源/Users/jun/Documents/lrmm/client-test/猎人mm客户端只读，旧项目资料只读。先核T924已有前沿中014入口/返程，有限核原XMP/SCT/原gate/zone数据和已支持机制，不重复相同解析器研究。给出root固定当前gate/zone查询键；不能声明本次已实服。

允许独占tools/build_world.py（只MAPS）、tools/map_registered_regions.py、tools/map-registered-regions.json，新增必要tools/record_t942_map014_evidence.py、tests/unit/test_map014_registration.py、tests/assets/test_map014_export.py，有限更新精确集合/manifest引用的现测试（先列范围），自己的task/docs/research/t942-map014.md/docs/evidence/t942-map014-source.json。root负责gateway/web所有消费者及主缓存，禁止修改。旧11图完整spec不变，不改通用解析算法或放宽校验。

自己的var/t942-assets独占构建五输出，复用已有全网格/region顺序/初始引用/图集独立像素参考核一次，报告动画/层级等真实支持差异。不因无配置/cache报回归，可显式LRMM_CLIENT_ROOT/LRMM_CONFIG与主venv。无联网/API/SQL/游戏/Chrome/进程/凭据/共享cache操作。若现格式可直接接，立即落地，无需先交研究等下一任务。交付可根接线的提交、5输出+input/output manifest、必要全局hash、定向测试及边界、独有var归档清单后停止。主agent审查后顺序集成和真实验收；你只进入待验收。

## 交付与待验收（2026-12-09）

基线db125c61。014原源适用现路径，已直接新增注册并在本树`var/t942-assets/after/maps/014`构建五输出；旧11图完整spec和迭代顺序不变。62项最终全通过（首轮唯一旧集合遗漏已补，原失败保留）；014全网格、原初始引用、region保序及全部图集像素核一次。无新通用解析、实服、SQL、网络、浏览器、进程、共享缓存或主库改动。

原资源、首选023/102→014/103与返回、另一支路/025边界、精确当前部署查询、全局manifest SHA与root消费者接线详见`docs/research/t942-map014.md`；19原输入/五输出SHA、两区原字段/六原gate、旧11图完整spec见`docs/evidence/t942-map014-source.json`。只进入待root审查/集成/真实验收，不宣称已实服。

### 复现

`before/map-registered-regions.json`取基线db125c61的同文件；`before/map-preview-specs.json`取同基线build_world MAPS字面量。不要用已新增014的当前文件伪造before。显式环境避免误取配置/共享缓存。

```sh
export LRMM_CONFIG=/dev/null/t942
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_playable_maps.py \
  --map 014 --output-dir var/t942-assets/after
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/record_t942_map014_evidence.py \
  --client-root "$LRMM_CLIENT_ROOT" \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw \
  --output-dir var/t942-assets --evidence docs/evidence/t942-map014-source.json
LRMM_MAP014_EXPORT_ROOT=var/t942-assets/after PYTHONPATH=tests/unit:tests/assets:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_map014_registration test_map014_export test_map006_registration \
  test_map003_registration test_map017_registration test_map113_registration \
  test_map114_registration test_quest2_map_registration test_map_registry \
  test_map_registered_regions test_map_region_assets -v
```

### 独有var与停止

唯一独有目录`var/t942-assets`：before两文件、after/maps/014五输出、inspection.json、build.log、tests-01.log、tests-final.log、source-replay.json、validation.json、input-output-manifest.json、archive-manifest.json。archive-manifest记录自身以外全部大小/SHA；root里程碑清理前须整体归档核hash，不能丢失五输出/失败及复现记录。无后台进程或自有实服会话需释放。本任务提交后停止，不自行删除树/分支或外推送；root待当前经济流程正常退出后顺序接线。
