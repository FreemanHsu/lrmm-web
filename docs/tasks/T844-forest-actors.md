# T844：113已见森林怪物原基础资源

基线 `6318d2e`，隔离分支 `codex/t844-forest-actors`。只改 gameplay builder 的资源族注册/默认选择和来源报告，以及有限资产测试、本文。原客户端只读，client_root 由主库本地配置读取，不输出配置内容；所有生成物仅在本树 `var/t844-assets/`。未改公共 web/state/render/index/manifest/build_preview，未操作 Chrome、网络、游戏、API、SQL、进程或主缓存。

## 选择依据和实现范围

T810 `docs/evidence/t810-map114-actual03/report.json` 的实际113 kind4并集为381、421、422，SHA256 `8b5e79277022405eb5eb6f27376b729d8a7d7dfc95a80df1e9c36afa71bae56c`。只读主库T841 `docs/evidence/t841-self-effect-actual01/report.json` 再见421，SHA256 `0952eb8ac1e5ffb94de8931bf30861d6558360fed5ef78a2401f48b5e1837691`；后者不成为测试运行依赖。不是依据怪物名称猜测地图分布。

|资源|原SCT名称|原精灵|AN帧|导出纹理|动作片段|步引用|
|---|---|---|---:|---:|---:|---:|
|381|树妖长老|mh525|130|204|48|664|
|421|蓝猪|mh542|135|192|48|584|
|422|超级变异小恶魔|mh175|195|308|48|592|

三者均为单启用layer0，五bank、八方向、动作0–5；使用现有INA direction offset/rotation/bank/flip、AN RGB555透明像素及anchor导出。没有新增解析或渲染规则。FOREST_ACTORS默认追加三项，33→36；显式 `--actors` 与去重行为保持。源SCT和六个AN/INA固定SHA参与既有发布前校验，源变化、缺失或越界帧引用明确失败。validation新增 `forest_selection_sources`，现有输出结构不变。

**422 SCT第8列为810，属于既有记录的非零效果字段。这里只导出基础AN/INA，不解释或绘制该附加效果。** 不把它标为完整视觉验收；其它特殊效果/颜色变体、原速度/触发窗口与Windows表现继续待验。三者缺动作、空原帧、越界引用均为空。原物品图标缺失17项保持既有事实。

## 有限核验

独立新测试验证T810实际选择、原SCT映射、源/产物SHA、全部144 clips/1840步引用，并独立应用原五bank反射规则（不调用生产resolve）。AN像素使用既有独立 `research_core_icons.an_frames/pixels` 解码，704个纹理逐像素比较透明RGBA、mirror、anchor及atlas边界。对三者分别注入SCT/INA/AN缺失和变更，以及非法帧，均在发布目录创建前拒绝。

定向运行15项：首轮14通过、1错误，42.839秒；错误为新证据读取检查器假定正常退出的world必为dict，遇真实 `world=null`，不是产品/原资源缺陷。将空态显式视为空世界后，仅重跑该项，1/1通过、3.427秒。两轮无跳过，15个不同检查均最终通过，未将日志改写成一次全绿。已通过的独立像素/源守卫/旧资产回归不重复运行。

T425测试仅更新新增族集合/总数断言，并增加LRMM_ASSET_TEST_TMP支持，避免写其它任务var；T614/T604只更新默认族集合断言。T614完整4项、T425完整6项及T604原197选择/坏源两项已验。T604地图缓存专项未跑：此树无地图缓存，与本改动无关，未声称回归失败或通过。

基线builder先在 `baseline/` 独立构建33项，新builder在 `default/` 构建36项。`inspection.json` 证明旧33个actor metadata全部相等、33 PNG及items.png、game-catalog.js/json共36文件逐字节不变。默认validation SHA256：`9df6dac98f55f2edc7388e7d56b1bcdcada003b2939ca039ec6cbbf8cec01d4a`。

已目视六张接触图 `contact-action-0.png` 至 `contact-action-5.png`，每图3资源×8方向、各动作中间步；原树妖/蓝猪/小恶魔造型、透明边缘、方向及死亡残姿保持原像素。接触图只用于检视，非运行素材。没有用接触图冒充正常页或Windows验收。

## 复现与交接

在整合后的仓库中，主agent可独占重建主缓存；本任务实际命令输出路径为自己的var：

```sh
LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json PYTHONDONTWRITEBYTECODE=1 \
 /Users/jun/Repos/lrmm-web/.venv/bin/python tools/build_gameplay_assets.py \
 --output-dir var/t844-assets/default

LRMM_CONFIG=/Users/jun/Repos/lrmm-web/config.local.json \
 LRMM_ASSET_TEST_TMP="$PWD/var/t844-assets/tests" PYTHONDONTWRITEBYTECODE=1 \
 PYTHONPATH=tests/assets /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest \
 test_forest_actor_assets test_beginner_actor_assets test_map023_actor_assets \
 test_quest2_route_assets.Quest2RouteAssetsTest.test_original_197_mapping_sources_and_default_selection \
 test_quest2_route_assets.Quest2RouteAssetsTest.test_missing_changed_sprite_and_invalid_reference_publish_nothing -v
```

必须先归档整个 `/Users/jun/.codex/worktrees/t844/lrmm-web/var/t844-assets/`，包括：

- `baseline/`、`baseline-builder.py`、`baseline-build.log`：旧33对象及共享输出的精确基线。
- `default/`、`default-build.log`：新36对象PNG/JS/catalog/源与产物SHA validation。
- `inspect_artifacts.py`、`inspection.json`、`inspection.log`：完整SCT行、INA信息、全部动作/方向/步引用、两份实样来源hash及逐文件等价证明。
- 六张 `contact-action-*.png`、`tests-initial.log`、`tests-recheck.log`、`archive-manifest.json`：可复现检视与原始失败/修正记录；manifest枚举全档案（不自哈希）。

公共缓存清单、正常地图实际显示及Windows对照由root验收。交付提交后停止使用本树；root核验集成补丁等价、测试/产物及无独有未保存成果后，先归档再于里程碑清理树/分支，不推送、不改main。
