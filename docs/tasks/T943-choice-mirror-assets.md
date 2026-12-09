# T943 · 高级学习NPC256及邻近260原外观

共同基线为建树HEAD。root当前014接线/后续实际路由；只做隔离原资源映射/构建，不操作游戏。最新真实依据docs/evidence/t937-weaken-actual02/report.json allocation_result：057 kind5/key5:27 id27→resource256/[85,118]，key5:28 id28→resource260/[87,124]；allocated9-level1.png两者仍临时点标记。256选择之镜高级学习已真实成功；260业务未授权扩大。此前root把第二个误写257已在root-review correction纠正，别混淆实体槽与资源号。

必读CURRENT/CONTRACTS、T839-town-npc-assets相关任务、tools/build_npc_assets.py、tests/unit/test_npc_asset_mapping.py及tests/assets/test_town_npc_assets.py、actual02上述两记录和截图必要部分。源/Users/jun/Documents/lrmm/client-test/猎人mm客户端只读。沿现NPC命名空间/严格SCT/INA/AN/RGB565/原锚点/等待循环；有限核N0256/N0260与对应原sprite；普通已支持格式直接注册构建，不重做原链研究；新机制则准确定位缺口，禁止用普通渲染器猜凑。

只允许tools/build_npc_assets.py（两已确认资源注册与必要原格式有限适配，若需公接口先告root）、tests/unit/test_npc_asset_mapping.py精确全集、必要现asset测试集合/历史hash来源规范修正、新tests/assets/test_choice_mirror_assets.py、自身task/research/evidence。先列测试修改范围。禁止web/gateway/共享assets-manifest/cache/原目录/其它任务记录。全部输出自己的var/t943-assets，明确独占输出路径，主venv可用；不打印凭据，不调用account读取。无API/SQL/网络/Chrome/游戏/网关操作权。

全原帧像素及锚点一次独立参考核；原已有NPC完整actor/PNG不变；正常页面消费者由root接。交付干净提交、源证据、两新actor/构建输出与manifest、有限测试和差异/未验范围、独有var归档清单后停止。无需为已有普通NPC格式反复Windows研究。外观新增不代表服务新增或整个高级学习验收完成。

## 交付结果（2026-12-09，待 root 接线）

基线 `dbad0732`，隔离树 `/Users/jun/.codex/worktrees/t943/lrmm-web`。已注册 `npc:256 → np057 / 选择之镜`、`npc:260 → np048 / 技能创始人`，两者都是七字段 type51/count0、loop flag5、raw field4=0 的既有普通 SCT。没有解析器、公接口或服务权限变更。原源严格只读，显式使用任务给定路径；未读取账号配置、调用网络/API/SQL/Chrome/游戏或修改主缓存。

来源 `docs/evidence/t943-choice-mirror-assets.json` 固定六源SHA、原SCT元数据、全部INA引用、原帧尺寸和锚点、actor/PNG摘要，以及 T937 actual02 allocation_result 的两条完整实体和 report/截图摘要。已直接核截图仍为 #27/#28 临时点，实体分别是5:27/resource256/[85,118]与5:28/resource260/[87,124]；资源260不是257。

两INA均仅action0/direction1/layer0，flags32、rotation0、aux0、事件全-1，无新混色、镜像、层级或格式语义。256七帧依次重复 `[8,6,6,6,6,6,6]`（44步）；260七帧 `[6,4,4,4,4,4,4]`（30步）。保留每步50ms、回step0等待3000ms，总周期5200/4500ms；沿既有RGB555源色导出和原anchor/y-7约定。普通已支持格式直接复用，未重开原EXE研究。

## 修改与有限验证

- builder只新增两项固定指纹映射；unit精确全集由34增至36。新`test_choice_mirror_assets.py`核原SCT、六源SHA、全部INA引用与语义、等待时序、14帧独立scanline像素/透明/锚点、逐个坏源拒绝且无部分发布。
- 九个历史asset测试只追加默认catalog两项；T721历史hash还原明确排除后来新增256/260及独占源，历史31资源输出字节摘要仍严格不变。
- `test_npc_asset_mapping.py` 8项、新asset 3项、九个被修改的历史catalog断言，共20项通过；历史断言复用一次独占构建，只调用对应方法，不运行其setUpClass及全部旧像素检查。
- 修改前独占baseline34 NPC与修改后默认36 NPC完整对照：所有旧34 actor对象及PNG字节完全一致。PNG256 SHA `f152f9be6549ad9420859c185ac9e415ed57f6f995ec99ae56fbdb086c66f04c`；PNG260 SHA `5948770a8eab31bc84d60eee416b3a3f0384f2b17585d65b1939fa47b8b9ea65`。
- `git diff --check`通过。前置准备曾因字符串同时匹配MARKED_VERIFIED触发写前assert，随后用完整行匹配；只有baseline已经生成，无源文件改动或验证结果被覆盖。一次只读报告探针误将views列表当字典，改从steps/allocation_result读取；均为准备脚本问题，不是产品缺陷。

## 独占产物、复现与清理交接

整个 `var/t943-assets/` 共79文件，必须先归档核hash再清理：`baseline/`37文件、`output/`39文件（36张PNG与完整npc-assets.json/js/validation）、`run_validation.py`、`test-results.json`、`delivery-manifest.json`。manifest列其余78文件共3,178,258字节并明确排除自身；test-results保存完整两新actor、六源摘要及20项运行日志。没有在其它var或共享web写生成物。

复现（显式原目录，禁配置读；输出限此树）：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -B var/t943-assets/run_validation.py
```

脚本自设LRMM_CLIENT_ROOT/CLIENT_ROOT、LRMM_CONFIG不存在哨兵、LRMM_ASSET_TEST_TMP为独占var；需要保留baseline以比对旧34输出。也可只用既有builder `--client-root /原目录 --output-dir /独占目录 --resource 256 --resource 260`输出两项，不改公共build接口。

本任务只交付离线原资源；正常页面、缓存消费者、实服显示、Windows显示模式与初相仍由root接线或保留欠项。新外观不代表260服务开放或整个高级学习完整验收。提交后子任务停止，无持有角色、进程或子agent。root验收集成后按里程碑归档上述79文件，核补丁等价/实际集成与无独有未保存成果，再清理任务树和临时分支。
