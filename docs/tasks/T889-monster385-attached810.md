# T889 · 实际385的原附加810复用

目标：T888已确认385/mh523与422都在固定monster.sct列8引用810；将现有原ef810层接到385正常实体/自有宠物，保留422。复用已验原6帧/25ms/混色与生命周期，不重解新效果、不另造图层或玩法。共同基线为本任务提交。必读CURRENT、CONTRACTS森林附加条目、T888任务/research、原T843/T844相关记录、tools/forest_attached_effect.py/build_forest_attached_effect.py、web/forest-attached-effect.js及gameplay-ui.js接线和相关tests。

只确认必要具体差异：固定原表385同列810已充分，现原通用附加路径是否按该列而无仅422特例（复用既有原窗口；若有未知分支准确报告，不重做框架）。如果证据足够即实现配置映射[385,422]，不要在两处继续堆重复硬编码；保持现Forest类名兼容，profile可按清晰固定多资源含义升级并协调root。

修改归属仅tools/forest_attached_effect.py、tools/build_forest_attached_effect.py、web/forest-attached-effect.js、web/gameplay-ui.js的forest接线、现相关unit/JS测试、本task；不得改world-player/index/正常Chrome/其它技能/公共契约。root负责冻结最终profile/主缓存发布与正常Chrome，子任务资源只本树var/t889。默认无原资源检查、显式原资源隔离构建与原422回归；新增385同代/换代/死亡/自身宠物/NPC namespace隔离仅有限增量。完整INA声音或385攻击动作不属于本任务，不用临时效果掩盖它们。

禁止实服/API/SQL/Chrome/进程/凭据/配置/原目录写入/共享缓存。完成提交本地分支、测试/源与输出hash、profile接口及独有var/未验范围，更新本task后停止待root。


## 子任务有限交付 · 2026-12-09

基线 `12b535d7a021a1f13f85f16b3c469a1bed1cff92`；独立树 `/Users/jun/.codex/worktrees/t889/lrmm-web`，分支 `codex/t889-monster385-effect`。已读本task、CURRENT、CONTRACTS森林条目、T843/T844/T860/T864/T888及T888 research。祖先/本树未发现适用AGENTS。本次仅修改本task、两个forest工具、forest JS、gameplay-ui的三处forest接线及现两份测试；没有改world-player/index/共享记录/配置/主缓存/原目录，没有网络、Chrome、实服/API/SQL或服务进程操作。必要沙箱提升仅本树文件和本地提交。

### 复用证据与实现

T888已核385/mh523与T860的422/mh175都在固定SHA的monster.sct列8为810。只复读T860已归档原窗口：`4174e5..4174f9`从实体word+e2取resource，乘0x34后读取`8a26aa`，只检查effect是否非零；`41784d..41785f`用同一索引作推进门。不存在422比较或独占分支。原`417600`先效果后主体、逐实体首实际绘制初始化及25ms循环的证据原样复用；未重新反汇编、开发decoder或重建基础演员。

root已确认冻结新profile `forest-ef810-rgb565-v2`、schema_version=2、`resources=[385,422]`，替代旧单`resource`字段；固定effect810、六帧/25ms/150ms、锚点/混色/层次及来源四pins保持。类名`ForestAttachedEffect`、global `LRMM_FOREST_ATTACHED_EFFECT`及draw/step25ms/retain/clear签名不变。新增实例`supportsResource(resource)`，UI的实体/自有宠物bindings与sprite都调用它，不再在UI重复维护资源编号。绑定身份仍完整包含resource，因此同key换resource也是新相位。

旧profile `forest422-ef810-rgb565-v1`/schema1/单resource422继续接受且严格只支持422；混用v1/v2字段、错schema、资源缺失/顺序变化/额外资源均拒绝。新JS和旧缓存一起加载时仍显示旧422，不能宣称385已经发布；root需要重建新包后验正常页。无效/缺资源不初始化counter、不阻挡主体。

### 有限检查

- 默认Python **2项通过、原资源class显式跳过1组**（0.305秒）：不再隐式访问本机原客户端，原资源检查必须显式设置`LRMM_CLIENT_ROOT`。未声称默认原资源通过。
- 显式原目录Python **6项通过**（0.472秒）：新字段、六帧锚点/timeline/全部23,334像素与T860相等、原固定SHA守卫、输出复现和安全路径。所有输出仅`var/t889`。
- JS归档fixture **12组通过**；随后实际构建v2包 **12组通过**。复用原9组像素/裁切/首帧/离屏/身份清理，并增加资源身份与旧v1边界，以及分别385/422的正常GameplayUI方法专项：效果先主体、移动/转向/死亡同相位、选择generation不重置、entry换代、同owner key优先自有宠generation、收回/再召与宠换代、NPC namespace排除、暂停/sync/epoch地图/删除/offline清理。
- `git diff --check`通过。没有首轮失败、没有重跑全项目经济或地图门禁；canvas专项为Node合成画布与真实方法，不是Chrome/Windows/实服。

实际构建原四源SHA仍为T860的固定pins（manifest列全），三个输出：

|输出|SHA256|
|---|---|
|forest-attached-assets.js|`9b7b9eb099f8007ccc263a4fa612a00f02d1122be4c0d746658a09e88a0025ac`|
|ef810-pack.json|`73a5da809336ea35cd81e2e1808581c4a8314e5aaecc8c49b44a1cc6b4b2a126`|
|manifest.json|`6dbc57710df5f40306dbcb9b29609aac22f78ff6954f410234d6ce0169c3506e`|

### 复现、独有材料及停止边界

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python \
  tools/build_forest_attached_effect.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --output var/t889/assets
LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  LRMM_FOREST_TEST_TMP="$PWD/var/t889/tests" PYTHONDONTWRITEBYTECODE=1 \
  /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover \
  -s tests/unit -p test_forest_attached_effect.py -v
node tests/js/test_forest_attached_effect.js var/t889/assets/forest-attached-assets.js
```

必须归档整个本树`var/t889`：`assets/`三个实际资源文件、`build.log`、`python-default.log`、`python-original.log`、`js-fixture.log`、`js-built-pack.log`、`artifact-sha256.json`；最后一个记录六修改源/复用证据/前述产物hash，不自哈希。tests目录为清空后的临时目录，无独有成果。提交后停止使用本树，root核补丁等价/集成/成果与归档后在里程碑清理。

未验：root主缓存发布与正常Chrome、实地图385/422、Windows原像素/色深/播放及罕见父级隐藏/变形。385原攻击时序、INA声音、其它effect编号没有扩展；本交付只标385与422原附加810的有限离线支持，不标完整视觉或整个地图完成。

root已审集成3b60c207→a26fba5d；独占发布v2三个缓存与隔离产物逐字节相等。真实包12JS组通过，默认2Python通过/原资源class跳过（显式原资源6已由子任务通过）。正常Chrome增量沿T888同驱动共10项/4.252秒通过：385/422固定映射、六基础动作下385层先主体、真实25ms推进、pagehide清理及无状态/请求写入；root目检385画面。归档evidence/t889-monster385-effect。无新增实服/Windows，原动作声音仍欠；本树停止，待T891并行批次边界归档完整var后清理，不删活跃T890/T892。
