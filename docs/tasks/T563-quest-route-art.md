# T563 — 任务1路线的四个原始角色图集

2026-12-08；隔离树 `/Users/jun/.codex/worktrees/t563/lrmm-web`，分支 `codex/t563-quest-route-art`，基线 `8e61084`。只交付 NPC210 与003任务三怪的默认图集注册、固定原源及必要离线验收；未改协议、service policy、web/runtime、默认manifest或root缓存，未用网络、SQL、Chrome、游戏/API、凭据、registry或共享缓存。

## 实施与原来源

|资源|原SCT映射|原INA有效层|动作/方向|AN总帧 / 导出纹理|导出步引用|
|---|---|---|---|---|---|
|NPC210 德比|N0210 → sprite5 → np005|0|action0 / 1向|6 / 6|18|
|怪物149 天使蜜蜂|monster行149 → sprite44 → mh044|4|0..5 / 8向|135 / 196|640|
|怪物201 刺球|monster行201 → sprite63 → mh063|1|0..5 / 8向|105 / 148|528|
|怪物252 尖甲虫|monster行252 → sprite97 → mh097|1|0..5 / 8向|145 / 212|720|

三怪选择直接复用 T558 原 `s_mob` monster_type149/201/252、map003 来源，不重新研究掉率或玩法，不计入 T415/T419 的 `BEGINNER_ACTORS` 实服观察集合。新的 `QUEST_ROUTE_ACTORS` 进入默认18怪列表，validation中单独注明 `T558 original configuration; not live observed`。正常预览已有builder调用路径可复用，root需重建缓存后再做实际地图显示验收。

N0210精确解密为 `210\t德比\t5\t5\t1\t51\t0`，无正文，完全符合现有type51/body0解析器；不用新增SCT宽松布局。原np005 action0有18步，0..5每帧重复3步，单向、不镜像、flags32、辅助字段全0、事件全-1。复用已验25ms逻辑tick、每步50ms、step0暂停3000ms，总3900ms；原锚点y-7仅应用一次。

三怪Monster.sct完整SHA `accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820`，每个精确sprite与INA/AN SHA在builder固定，改变或缺文件在发布前拒绝。保留原单层、8向5bank及镜像解析、锚点和默认50ms动作步，不改既有15个actor。源、逐帧像素摘要、全部1888怪物步引用与NPC18步、输出SHA和旧记录摘要见 `docs/evidence/t563-quest-route-art-source.json`。

三怪AN各有15个原空帧，但**均未被这6动作×8向引用**；三个 `empty_source_frames` 都是空列表，新556个怪物纹理与6个NPC纹理都有实际源帧，没有缺帧回退。INA事件分别157/150/152已记录；现有gameplay导出只处理帧，不执行事件，所以本交付不宣称完整攻击特效、音效或原Windows时钟等价。没有缺文件、越界或需要新增投影/图像合成的资源缺口。

## 验证与可复现命令

先用未修改的基线builder在 `var/t563-assets/before` 构建默认7NPC和15怪；修改后相同目录结构输出到 `after`。分别逐项比较7个 `npc:*` 与15个数字怪物的完整actor JSON和PNG，全部不变；game-catalog JSON/JS和items.png亦逐字不变，不混淆两个ID命名空间。四个导出PNG已目视：德比持枪守卫、蜜蜂、花形刺球、甲虫，目视仅为离线图集检查。

```sh
LRMM_CONFIG=/dev/null/task-no-config \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output-dir var/t563-assets/after

LRMM_CONFIG=/dev/null/task-no-config \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py \
  --output-dir var/t563-assets/after

LRMM_CONFIG=/dev/null/task-no-config \
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
PYTHONPATH=tests/unit:tests/assets:tools \
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest \
  test_npc_asset_mapping test_npc_assets test_skill_npc_assets \
  test_service_npc_assets test_beginner_actor_assets test_quest_route_assets -v
```

既有33项专项全部通过，保留全部旧机制断言；获root批准仅扩展4处NPC精确默认集合及1处gameplay默认集合。新6项覆盖精确来源/命名/原配置分类、NPC双周期、三怪全部动作方向/镜像引用、所有新纹理独立scanline像素及锚点/透明、旧22记录及PNG一致、缺文件/破坏SHA/越界引用不发布。首轮39项20.141s中旧33项及新4项通过，新2项因测试误将AN空记录等同导出引用空帧而失败；按真实引用修正新测试后仅重跑6项，不重启已通过的旧验证。新6项最终全部通过，8.113s、无skip；实际日志 `var/t563-assets/quest-tests.log`。

## 集成与里程碑清理交接

独有材料全在 `var/t563-assets`：`before/`未修改默认输出、`after/`新增默认输出、两次原测试日志、生成证据的 `record_evidence.py`、`archive-manifest.json`（除自身外全文件大小/SHA）。临时新测试目录自动清理。root清树前需核该manifest并复制归档，保留基线产物与原日志，不仅复制新增4PNG；它们支持旧资源无变化复验。原客户端只读、没有原游戏文件入Git。

root后续负责正常缓存/manifest接入和实际地图显示、移动、任务随机掉落及恢复验证。本阶段不等同整个任务1可玩完成，不再扩展全资源研究；提交后停工，待root在合适里程碑统一验收归档及清理工作树/临时分支。
