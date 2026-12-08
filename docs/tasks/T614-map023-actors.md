# T614：023 当前实际可见怪物资源接入

基线 `2953b6ff8a20da4944e1b457c6f22d2b429ca41e`；隔离树 `/Users/jun/.codex/worktrees/t614/lrmm-web`，分支 `codex/t614-map023-actors`。仅离线，完成后停工待 root 验收。未运行浏览器、网关、实服/API/SQL/原客户端，未改公共 web/gateway/manifest/CURRENT 或主树缓存。没有扩大地图研究。

## 实现与来源

T612 的 `before_normal_close`/epoch211/023 实际五实体包含198、215、247；root随后要求纳入 T613actual01 `entry_213` 同图实际可见256，该快照的 kind4 集合为197/198/215/247/256。T613 原报告失败状态保留；这里只引用进入时真实实体，不把整次采集改判成功。两个完整报告SHA与最小实体摘录保存在 `docs/evidence/t614-map023-actors.json`。

| resource | 原 monster.sct 名称 | sprite | enabled layer | 原AN帧 | textures | clips | 步引用 |
|---|---|---|---|---|---|---|---|
| 198 | 小可爱 | mh060 | 1 | 105 | 148 | 48 | 336 |
| 215 | 小鬼 | mh074 | 1 | 145 | 212 | 48 | 464 |
| 247 | 绿幽灵 | mh095 | 1 | 165 | 236 | 48 | 528 |
| 256 | 小滚珠 | mh100 | 1 | 145 | 212 | 48 | 688 |

`MAP023_ACTORS=(198,215,247,256)` 加入默认构建（19→23），保留原197和所有历史集合。固定原 monster.sct SHA、resource→sprite及四组AN/INA SHA，缺失/改变/映射错/越界在创建目标目录之前拒绝。仍用原有 `parse_ina / resolve / export_actor` 单层导出，没有新动画框架、合成层或动作猜测。

四种全部 action0..5 × 八方向，共192 clips、2016步引用、808纹理；独立AN scanline解码逐像素核透明、RGB、镜像和锚点，全部引用有效且没有引用空帧。仍沿现有50ms步长，不声称原客户端攻速、声音、INA事件效果或真实播放时序已验证。

已有 `web/gameplay-ui.js` 构造器读取全部 GAMEPLAY_ASSETS 并加载其atlas，`sprite()` 按资源/动作/方向取clip并用 dx/dy 绘制；新产物直接符合此机制，不需要公共UI接口改动。本次未执行浏览器，所以运行中实际图像加载及恢复后的表现仍由root接缓存后验收。

## 验证与复现

旧19种的描述序列化摘要、全部PNG、共享 game-catalog.js/json 与 gameplay/items.png 均与修改前独立构建逐字节相同。T604测试改为明确重建历史19集合，保留其完整旧输出哈希断言；地图产物只读复用T604已有结果。T425保留实际初心者集合断言，仅默认集合增加此独立有证据范围。没有重跑旧19种全量像素研究，复用其可靠证据并核产物完全相等。

最终11项专项/17.700s，零skip、零失败。三种阶段11项/16.615s成功日志也保留；收到256追加后因范围变化再跑最终集合。覆盖四种实际来源/原映射/所有像素锚点引用/缺失与变异源拒绝/旧19不变、T604四项及T425三个选择/哈希/CLI专项。`git diff --check` 与修改Python AST检查通过。

```sh
export LRMM_CONFIG=/dev/null/t614
export LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端'
export LRMM_MAP023_EXPORT_ROOT="$PWD/var/t614-assets/after"
export LRMM_MAP023_OBSERVED_REPORT=/Users/jun/Repos/lrmm-web/docs/evidence/t613-natural-leaf-actual01/report.json
export LRMM_ROUTE_EXPORT_ROOT=/Users/jun/.codex/worktrees/t604/lrmm-web/var/t604-assets/after
export LRMM_ASSET_TEST_TMP="$PWD/var/t614-assets/tests"
export TMPDIR="$LRMM_ASSET_TEST_TMP"
mkdir -p "$TMPDIR"
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_gameplay_assets.py --output-dir "$LRMM_MAP023_EXPORT_ROOT"
PYTHONPATH=tests/assets:tests/unit:tools /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_map023_actor_assets test_quest2_route_assets test_beginner_actor_assets.BeginnerActorAssetsTests.test_selection_is_observed_kind4_union_plus_legacy test_beginner_actor_assets.BeginnerActorAssetsTests.test_hashes_bind_sources_and_outputs test_beginner_actor_assets.BeginnerActorAssetsTests.test_invalid_ids_publish_nothing_and_cli_override_is_exact -v
```

根树已集成T613报告时可省略 LRMM_MAP023_OBSERVED_REPORT；独立测试读取默认本仓库路径。T604树清理后把 LRMM_ROUTE_EXPORT_ROOT 改为其已归档 delivery/after（或只对四个新专项运行 `test_map023_actor_assets`，无需地图产物）。独立重建历史19基线可显式 `--actors 372 373 374 419 1318 2034 2035 1 2 3 4 5 204 205 206 149 201 252 197 --output-dir var/t614-assets/before`；本次before是在修改前基线构建，SHA均已保存。

## 交付与清理

全部独有材料在 `var/t614-assets`；after含23actor整包，root只需使用实际构建的 `gameplay-assets.js` 与四个新PNG，并按实际输出统一维护公共缓存清单。其它旧PNG/目录/物品图集不变。主树生成物与当前接口由root独占，本子任务不写入。

`archive-manifest.json` 列出该目录其余所有文件的相对路径、大小、SHA；清理前root须先复制归档并逐项核验，核补丁等价/集成验收和无独有未保存成果，再清理此树/临时分支。保留当前主集成分支及main；不自行清理、不推送。任务到此停止，未验：实际浏览器/实服时序与恢复表现、原版所有动作效果、地图对象动画及全量视觉还原。

root后续修正默认资源测试路径为builder.OUT，仍支持显式LRMM_MAP023_EXPORT_ROOT，避免日常测试依赖子任务var目录。无环境override四项通过，原首轮路径失败记录保留，像素/哈希断言不变。
