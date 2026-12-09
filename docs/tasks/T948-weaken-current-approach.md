# T948 · 技能9当前怪物有界接近

## 派工范围

- 基线 `9290bbcb`，独占分支 `codex/t948-weaken-current-approach`，工作树 `/Users/jun/.codex/worktrees/t948/lrmm-web`。
- 已读适用 `/Users/jun/.codex/AGENTS.md`、docs/HANDOFF、CURRENT、CONTRACTS当前索引、T937、角色9/火球driver、角色9单测和完整资产helper。最新root派工允许本地推进，覆盖旧交接暂停；实服操作仍仅root。
- 只修改 `tests/browser/test_owner_weaken_live.py`、`test_fireball_live.py`最小接近公共抽取、对应有限unit和本任务文档。保留unit新名及源指纹。
- prepared前提是fresh `9lv1/allocated5`，禁止回城、重新学习及分配。003等当前地图不再向057东门历史坐标移动。
- 复用当前visible实体、24格/17节点/最多4段接近；每段完整资产/写入预算、原导航、所有party native门保护保留。必要时复用正常resync取得stationary快照，重新选择当前代次目标。
- 任何活动宠HP/MP跨恢复变化保持严格停止，报告保留review；不得豁免、预测或重发技能。
- 无实服/API/SQL/进程/共享缓存/凭据权限，不改主树、不push。只执行离线有限行为验证，日志在本树 `var/t948` 或 `/tmp`。

## 完成标准

有限测试覆盖当前图不误走057出口、近距零移动、远距有界接近、无合法路径停止、fresh恢复目标换代重选、资产review停止、party门保护及旧火球行为保留；提交干净最小成果给root顺序审查。实服施放、随机、伤害、保存与原视听均未知。

## 结果

实现完成，待root审查集成；未执行实服。

- `approach_visible_monster`仅抽取旧fireball当前实体接近块；原24格、17节点、目标周围4格、最多4段以及 `INTERIOR_PARTY` 全员local/reported native门保护不变。旧fireball登录、survey、无条件接近后resync、selector/recoverable策略保持原样。
- 技能9每次从fresh快照开始，先核完整资产、预算和零先前98，再选目标。只有fresh057才可用原东门→003路线；003及其它允许图直接当前怪物接近，不使用历史怪物/坐标为目标。
- 先核技能9lv1/allocated5/MP，再把目标缺失或stationary前像缺失视为可准备条件，不能让坏技能前提触发移动。现有prepared经济禁止和unit改名/源指纹路径保持。
- 必要stationary恢复使用原正常resync；同图、新epoch、仅100/105、恰好一个请求、完整资产审核全部通过才重设预算锚点。接近前后各至多一次必要恢复，禁止循环恢复。活动宠HP/MP跨恢复变化仍停止并保存review；没有新增豁免。
- 当前实体晚于ready时至多等待3秒；接近后至多等待10秒当前合法目标，每个完整观察都核资产和预算。最后及施放前再次按当前epoch/resource/entry_generation/MP选取，不用approach_hint绑定施法。无路径/超预算/未决/不合法前提停止，不重发。

## 有限验证

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:tests/browser:gateway /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest test_owner_weaken_live_driver test_fireball_live_driver test_owner_weaken_assets test_pet_active_family_live_driver -v
node tests/js/test_party_navigation.js
git diff --check
```

53项Python通过（角色9 driver22、火球driver7、完整资产10、共享活动宠driver14）；party navigation JS通过；diff检查通过。新测试执行实际抽取的JS planner，覆盖24/25格、17/18节点、主人/第三宠native经过门、local18/reported50节点与actor代次不符拒绝；验证最多4段传参、逐段资产拒绝后零下一次写入。角色9覆盖003不误出城、057限定出口、近距不动、无合法路径、坏技能前提、先前98阻断、晚到实体、fresh恢复代次重选、活动宠HP/MP下降保留review、不重置预算、恢复map/write漂移拒绝。

日志保留 `/tmp/t948-finite-tests.log`、`/tmp/t948-party-navigation.log`，无需缓存和服务。不运行全默认/实服/浏览器；本次合成状态与只读归档fixture只验证driver守卫，不能代表真实9施放、伤害、45结束、拒绝、随机0/14、保存、原视听或宠恢复问题已解决。动态碰撞可能按既有接近策略停止；未扩大碰撞重规划权限。

## 交付

仅上述两driver、对应两unit及本task共5文件。root顺序集成前核diff与当前HEAD；未push，未改主树。无独有构建缓存/进程需接管。
