# T839 · 057实际可见NPC686、269原版外观

2026-12-09；基线 `2e7300c8`，独立树 `/Users/jun/.codex/worktrees/t839/lrmm-web`、分支 `codex/t839-town-npc-assets`。本交付只含离线注册、专项与独立构建产物，待root集成正常缓存并验收页面。本代理没有Chrome、网络、游戏、API、SQL、进程操作，没有修改原目录、主web、共享manifest或公共renderer/state/API。

## 结果与来源

root提供T836 fresh实体依据：057 kind5 `id42 → resource686 / cell152,39`，`id31 → resource269 / cell152,47`。本任务没有重新观测实服，注册键始终是 `npc:686`、`npc:269`，不把实体槽当资源，不与宠物数字269混用。现有页面构建/渲染通路已支持NPC命名空间，root发布缓存后可使用原图替代临时标记；本任务不声称页面已验。

|资源|原SCT名称|sprite|原帧/INA步|等待循环|
|---|---|---|---|---|
|686|宠物管理员|np551|13/32|4600ms|
|269|合成能手|np014|6/18|3900ms|

两份SCT均严格七字段、type51/count0、无body，loop flag5，raw field4为0；直接沿既有解析路径，不新增布局例外。两个INA均action0/direction1、只启用layer0、flags32、rotation0、aux0、事件全-1，无镜像或特殊像素语义。np014各帧重复3步；np551帧0..12步数为 `[2,2,2,5,2,2,2,2,2,5,2,2,2]`。保留每步50ms、末尾原step0等待3000ms、原anchor与y-7位移。服务能力完全未扩展。

只通过主库 `settings.CONFIG` 读取 `local_config()['client_root']` 路径字段，未调用account或输出配置；原目录只读。六个固定源SHA如下，EXE沿现有固定摘要和加载链检查：

|源|SHA256|
|---|---|
|data/script/N0686.sct|0cd9345db6abcab4e73043422f9b1353d17d2e2ec7f27c73be9b41bc0538ba6b|
|data/sprite/np551.ina|2207a572e3cfbd6ae31ef009a4716c6573636974dff0da4c5f1fa12398d9a4b5|
|data/sprite/np551.an|f6cf6a72332d468747c833b0ad1aea4206b284d1e5b884d876ed6089d50af436|
|data/script/N0269.sct|c04bc260373ad653f9b010d27147a0e2661d9e9bb617fe575fb20e826883d47d|
|data/sprite/np014.ina|48f66a6805b8fd2169c7d3ce32cb2c18fb5235a1e441dab2805725e5291b3db9|
|data/sprite/np014.an|8090d00f1470ab24b9e07c6aa4b45bd0016dbedb436ba0ce0836c9081d87b0dd|

## 有限验证

- `test_npc_asset_mapping.py` 8项通过，0.030s。仅扩固定全集断言，原命名空间、纯导入和拒绝行为继续保留。
- 新 `test_town_npc_assets.py` 3项通过，0.183s：完整原SCT、源SHA、所有INA引用及等待时序；19帧逐像素独立scanline解码比对、透明与原anchor；逐个损坏六个源均拒绝且不发布部分结果。
- 修改前基线32NPC与新默认34NPC对照：旧32完整actor对象及PNG字节全部一致。新PNG269 SHA `522a460ba1c30b6a88a5bfd719299de7c6a9ab29329cb941f7e1f6dac547192b`；686 SHA `4f9d3861e93090f2b273931f06da8e8a612ad1100f6eac82fd06a67348282552`。
- 九个既有asset测试仅更新新增资源全集；T721的历史输出还原明确移除77/269/686及其独占来源，仍核原31资源全输出字节摘要。使用单次独立构建调用这9项catalog断言全部通过，0.041s；未全量重复旧像素/研究检查。
- `git diff --check`通过。未运行全套默认测试或将本树无缓存标为产品回归。

首次窄runner错误地让unittest suite执行旧setUpClass，NPC251因此读取本树不存在的web缓存失败；另外8项通过。失败保存在 `test-results-first.json`。改用FunctionTestCase仅调用已有测试方法后9项全过，未重跑已通过的新3项和8项。首次旧setup在本树创建的临时目录已自动cleanup，四个新建空目录已安全rmdir；最终生成产物只在 `var/t839-assets`。这属于记录器错误，不是生产缺陷，没有更改旧失败报告为成功。

## 复现与归档交接

Python为主库 `.venv/bin/python`；执行时设置 `PYTHONDONTWRITEBYTECODE=1`、`LRMM_CLIENT_ROOT`为上述配置得到的路径、`LRMM_CONFIG=/dev/null/t839`、`LRMM_ASSET_TEST_TMP`为本树独占目录。重建可运行：

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tools/build_npc_assets.py --client-root "$LRMM_CLIENT_ROOT" --output-dir var/t839-assets/output
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_asset_mapping.py -v
/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/assets -p test_town_npc_assets.py -v
```

必须归档整个 `var/t839-assets/`：`baseline/`含修改前35文件；`output/`含新37文件；`run_validation.py`为可复现窄检查器（运行依赖baseline，`--legacy-only`复用既有输出）；`test-results-first.json`保留首次记录器失败和已通过检查；`test-results.json`为最终20项及32旧资源对照、两新完整actor/源摘要；`delivery-manifest.json`逐项记录上述文件size/SHA。原资源不复制入Git；输出也不纳入Git。

root验收集成后先归档全部var、核manifest与Git补丁等价/实际集成和无独有未保存成果，再清理任务树/临时分支/附件。本代理完成提交后停止，无活跃服务或子任务，不自行删除树/分支。

## 明确未验

没有Windows、实服新视觉对照、正常页面临时标记替换、选择/移动/刷新/恢复新验证。root需集成重建缓存并在正常页面核原图与当次kind5资源号；本资源任务不重开NPC业务、经济、随机或全历史研究。Windows实际初相/时序/显示模式仍沿既有欠项保留。

## root有限集成验收

afcb015e集成，root复建全部34原NPC；旧32完整actor与PNG逐字节不变，197项缓存清单全核同。新3资产测试通过。复用既有map111浏览器driver新增显式town057模式，回放T836真实057快照，仅镜头移动：Chrome3项通过，两个原NPC绘制贡献/原图加载、实体编号与坐标保持，root目视两张正常画布，错误/禁止请求0且source stable、浏览器关闭。证据docs/evidence/t839-town-npcs。是新代码离线原快照视觉验收，不是新实服或Windows。整个76文件var已逐项校验并归档var/milestone-archives/t839/t839/var/t839-assets；旧runner失败保留。
