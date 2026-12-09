# T924 · 003 普通出口接入 006 马吉利塔西海岸

2026-12-09；基线 `3e03446a8f9d451e270407588103ecc1bff3a88a`，独立树 `/Users/jun/.codex/worktrees/t924/lrmm-web` / `codex/t924-next-playable-map`。本任务仅有限静态调查，结论足够实施后停止。没有产品、注册、配置、原源或共享缓存改动，没有网络、SQL、游戏、浏览器或网关操作。

## 选定入口与前沿结论

**下一批新增 006「马吉利塔西海岸」，玩家从已支持 003 的 attr102 普通出口进入，006 的 attr103 原路返回。** 复用当前普通切图、移动、区域碰撞与恢复，无需新增 NPC 或任务机制。CURRENT 中 slot2 的最后已知位置是003，可由 root 新登录核当前位置后使用；历史位置不能代替当次权威状态。

当前十图不是普通出口全部穷尽：固定原 gate 中，十图共有20条有向出边，其中6条离开当前注册集合，目标集合恰为006/014/160/161。全部20条和6条前沿已保存于 `source.json`。T816只排除了111–114组件的新增普通出口；不能将其外推为十图整体无新增入口。选择与003和023都有普通双向边的006后，未调查014/160/161的资源，也未深入NPC300/quest54或开放116。

| 路线 | 原 gate 行（MYD偏移） | 源 attr 格（含端点） | 目标 layer 与落点区域（含端点） |
|---|---|---|---|
| **003→006** | **36：3/102→6/103** | 102，x69..78/y27..30；40属性格、channel0可走30格 | 006 layer103：x50..62/y215..219；XMP offset399852 |
| **006→003** | **72：6/103→3/102** | 103，x48..63/y220..226；112属性格、channel0可走98格 | 003 layer102：x70..77/y33..36；XMP offset344932 |
| 023→006（已有图的另一路口） | 207：23/104→6/101 | 104，x19..26/y170..177；64/64可走 | 006 layer101：x224..229/y181..193 |
| 006→023（可延后验收） | 54：6/101→23/104 | 101，x230..234/y182..193；60/60可走 | 023 layer104：x28..35/y168..177 |

006的另一出边为offset63：6/102→2/103，**002未注册，不纳入本批路线**。规划时继续排除全部非目标出口，不能把bbox全矩形、channel0可走数量或静态落点当当前整队可达证明；完整flags、宠物通道、NPC占位与服务器实际位置仍参与现有路径检查。

普通 gate 机制复用T085的 `ClientMoveZone@080d44d0` 与 `GetRandomLayerXY@080cf3f0`：源属性匹配后使用目的图/layer；已审函数内没有扣GP/减物品。此处没有新增NPC菜单、物品或任务前置的证据，**不等于当前部署与全部目标区限制已实服验证**。当前两行gate及006部署仍由root有限核对。无额外反汇编，也不推断原s_zone字段是角色等级门槛。

## 原资源可实施性

006 XMP为399883B，SHA256 `8ae3ea9986139e147b5ee90ee035f687bf81fa31bb04a3e5ad9a4af3f331063c`；header0、256²、tile8/second4、11资源名、2114对象。尾从399761开始，122B=1计数+12×10B有序region+background0，恰EOF、无suffix。重复label1/2保持原顺序。完整可加入manifest的 `candidate_manifest_spec`、原12个区域及SCT行均已给出。

原map.sct第6行/offset148：`6 马吉利塔西海岸 442 512 4 0 0 0`；label列0符合当前注册region profile。tile8为208帧，全部16384个ground索引在界内，复用已支持023的原tile8。**second4只保留原值，不建第二地面图层**：T601已核1707通用loader读取第二字段却只以主tile字段调用地面加载与绘制；006沿同一header0及现有build路径，不为不同second数值重复调查或忽略已有证据。

| 资源 | 放置数 | AN帧 | 初始纹理数 |
|---|---:|---:|---:|
| ob008 | 1 | 6 | 1 |
| ob009 | 2 | 4 | 2 |
| ob024 | 1 | 2 | 1 |
| ob043 | 6 | 32 | 3 |
| ob045 | 5 | 28 | 5 |
| ob046 | 3 | 8 | 2 |
| ob086 | 1 | 2 | 1 |
| ob087 | 59 | 6 | 6 |
| ob351 | 1617 | 48 | 48 |
| ob352 | 8 | 21 | 4 |
| ob353 | 411 | 20 | 10 |

11组INA均严格单层0，AN容器均普通格式；2114个原action/step/direction初始引用全部界内且非空帧，category均0/1/2。83个初始纹理；只有ob024未被当前十图使用，但同一普通解析路径已经适用，没有新增格式需求。20个speed非零对象ID保留于JSON，仍沿现产品初始帧支持，完整动画另列欠项。本次只核容器、引用、tile头/索引、区域与源hash，**未做像素导出、绘制或真实进入**。

## 最小实现改动

1. `tools/build_world.py:MAPS`添加JSON中的 `candidate_registry_spec`，原名与既有 `nearest-center-clear-3x3` / mask7 preview。静态预览得[127,127]/[126,127]，不能作为服务器出生点。任务文字提及的 `tools/world_data.py` 实际不存在，注册入口为上述文件。
2. `tools/map-registered-regions.json`只新增006的 `candidate_manifest_spec`；`tools/map_registered_regions.py:MAP_IDS`加006并更新完整manifest SHA。保留原十图完整spec，不改变解析器或profile。
3. root同步 `gateway/map_collision.py:MANIFEST_SHA256`（DECODER自动引用），`web/map-collision.js`白名单及 `web/index.html`地图script/离线选择。正常在线入口是玩家走003出口，不需要伪造传送按钮或新HTTP操作。现build_playable_maps/build_preview已遍历MAPS，不复制独立构建器。
4. 以现 `tools/build_playable_maps.py --map 006 --output-dir <实施树独占var>`生成五文件，做一次006全网格/初始引用/像素与区域检查。同步旧十图生成JSON/JS/validation的唯一region provenance SHA，保留旧图源和图集，root最后更新主cache/assets-manifest。不要因全局manifest更新遗留旧图指纹不匹配。
5. 更新精确地图集合/manifest的相关测试，保留旧十图内容断言。有限运行006资源与共用registry/region/collision消费检查，正常页面实际载入即可；低风险资源变化无需重跑无关经济专项。实施沿T795-map113-build模板；既有T799移动/恢复工具和T803资源测试模式可复用，不新建另一套登录、原包、退出工具。

## root 精确部署核对项（本任务未执行）

先用当前持有的root只读配置工具，固定查询两条必需gate，不重查所有地图：

```sql
SELECT from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer
FROM S_Data.s_gate
WHERE (from_zone_idx=3 AND from_zone_attr=102)
   OR (from_zone_idx=6 AND from_zone_attr=103)
ORDER BY from_zone_idx,from_zone_attr;
```

要求唯一两行严格为 `(3,102,6,103)` / `(6,103,3,102)`。缺行、重复或不同目标均停止该实服路线，保留实际结果，不改DB/客户端gate去迁就。仅当也验023支线时另查 `(from_zone_idx,from_zone_attr) IN ((23,104),(6,101))`；预期 `(23,104,6,101)` / `(6,101,23,104)`。

root补充要求核对进入level/flag字段后，仅追加原s_zone.frm/MYD的三个固定payload读取，没有追查新机制：FRM列名从offset13302直接核定，MYD固定payload为003 offset150、006 offset367、023 offset1259。三个原记录都给出 `min_level=1,max_level=1000,restriction=0,item_idx=0,CollisionLayer=0,RootZone=0,Ability=0,PkZoneFlag=0,mob_able=1`。它们是原字段名/值，不是本任务新证明的进入条件公式。完整20字段顺序、原字节与两个源SHA在 `zone-fields.json`，明确不声称完整MyISAM活动行枚举或当前部署。

root可一次固定核对本批四gate和三个相关区字段：

```sql
SELECT from_zone_idx,from_zone_attr,dest_zone_idx,dest_zone_layer
FROM S_Data.s_gate
WHERE (from_zone_idx=3 AND from_zone_attr=102)
   OR (from_zone_idx=6 AND from_zone_attr IN (101,103))
   OR (from_zone_idx=23 AND from_zone_attr=104)
ORDER BY from_zone_idx,from_zone_attr;
SELECT idx,min_level,max_level,restriction,item_idx,
       CollisionLayer,RootZone,Ability,PkZoneFlag,mob_able
FROM S_Data.s_zone
WHERE CAST(idx AS CHAR) REGEXP '^0*(3|6|23)$'
ORDER BY idx LIMIT 4;
```

预期gate排序为 `(3,102,6,103),(6,101,23,104),(6,103,3,102),(23,104,6,101)`；zone按**身份键**匹配三个唯一ID，不依赖varchar排序，所选十列分别 `[id,1,1000,0,0,0,0,0,0,1]`。保留NULL、缺行、重复或差异，不强制转换未知值为0；实际部署差异由root判断，不覆盖配置或伪称原规则。无需为本次字段比较再做全范围怪物/NPC调查。

当前源/目标区XMP固定键 `map/003.xmp` / `map/006.xmp`，SHA分别 `4ecae0ae58ca452b4b479b14e8257105f7714c0fd858c5c1a0f99d39b48603ef` / `8ae3ea9986139e147b5ee90ee035f687bf81fa31bb04a3e5ad9a4af3f331063c`，应按root已有部署定位核对应服务实例；不猜端口/路径或重新扫整个服务器。

006实体美术可另批增量：只有首次快照暴露未知NPC/怪物影响流程时，查固定 `birth_zone_idx=6` 的 `s_npc(idx,type,birth_zone_idx,birth_zone_x,birth_zone_y)` 或该图相应现有spawn字段。基础往返不开放NPC业务，不凭未知怪物占位推断安全，必要时停止当前路径。此项只阻塞相关实体补全，不把全图生态研究变成资源接入前置。

## 一次玩家闭环与异常/恢复

- root冻结已接线源/缓存、持独占会话，从当次完整权威003状态开始；若角色仍在114，复用已有合法返回路线或使用现有003自有角色，不为本批强改位置/账号。先记录当前主人/宠、背包、装备、技能、GP、时效完整前像。
- 使用正常页面/产品整队规划移动到003 attr102，排除其余出口与当前危险实体；一次目标移动必须有同request和同代的实际75/76。NPC碰撞revision导致计划失效时沿T799修正等待原整队目标，不重发或把invalidated当reached。
- 通过B0/B1、新66/69与当前transition确认006；66实际坐标应落layer103，所有绘制/碰撞取当前epoch数据。到安全内侧做一次普通移动，核服务器反馈而非仅本地动画；精确目标从当次flags/占位与位置选择，不在静态研究中编造固定移动点。
- 正常刷新零POST；一次恢复仅走现有同步机制，核新完整66仍006、当前真实位置/整队代数与原资产，旧请求不重发、旧事件不作用于新图。复用共享登录/快照/原包/恢复工具，不因不同地图建立新经济意图。
- 走006 attr103返回003，新66落layer102；完整资产对比，GP/槽位/数量/身份等非生命非时效数据不得无解释变化。HP/MP与时效逐项保留，已有宠恢复回退债不能当允许任意下降的理由。正常退出，必要重登仍由root按首次恢复结果决定，不循环登录洗掉异常。
- 地图不支持、未知目标、传输中断、身份代际不完整、资产不明或路径危险时停止并保存当前事实；恢复只重建当前状态，不补成功收据或再次触发旧移动。若006未成功进入，不标可玩验收。

可交付状态是“006原资源已接、003↔006真实往返、006实际移动及恢复”；006↔023支线、002、NPC业务/怪物战斗、完整对象动画、Windows视觉/时序、特殊拒绝与更罕见断点仍列验收欠项，不把地图注册提升为整图全部机制完成。

## 证据、复现与停止

`docs/evidence/t924-map-frontier/check.py`复用现有固定gate白名单、XMP/INA/AN与region解码器；原目录rb只读，未导入decode.py/配置/缓存模块。完整25个006资源SHA、三图入口区域、20个已注册出边、6前沿及复用文档/解析器SHA保存于 `source.json`。gate FRM/MYD固定SHA沿T085且本次实际核同；T601等历史结论明确以历史来源复用，不冒充新Windows/现服结果。

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B \
  docs/evidence/t924-map-frontier/check.py
```

已执行exit0；输出 `source.json` SHA256 `2a932e3396bb83b243dac37db1e707f437a3d2e5a1561bad96e0e5dc25a68e52`。本任务无产品变更，未运行产品全套或重复旧图像素验证。两个有限脚本均已AST解析、重放逐字节一致，git diff检查通过。证据全部在允许的docs路径内；没有独有var产物、后台进程或共享缓存需另行归档。交付提交后停止，root接实施/验收；不会继续穷举其它前沿。
