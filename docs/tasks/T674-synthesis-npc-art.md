# T674：057 合成助手 NPC18/19 原版外观

2026-12-08；基线 `8981e91205294dacee9867d745fa7618a22240a7`，任务树 `/Users/jun/.codex/worktrees/t674/lrmm-web`，分支 `codex/t674-synthesis-npc-art`。有限离线实现完成，待 root 顺序集成、公共缓存与正常浏览器/合适实服移动恢复验收。未修改 gateway/web 业务、公共状态文档、共享缓存、原客户端或配置；未访问网络/API/SQL/Chrome/进程/实服，也未开放任何NPC服务权限。

## 实现及原源

生产修改仅在 `tools/build_npc_assets.py` 的 VERIFIED 增加18/19及固定指纹。18复用原np003；19使用新np011。两份原SCT适用已有type4布局，无parser、解码器、renderer或时序实现改动。独立 `npc:18`/`npc:19` 身份、原名称、SCT指纹和 atlas URL 保留，不建立数字怪物key别名。

|来源|字节|SHA256|
|---|---:|---|
|data/script/N0018.sct|644|9ebfadb8965bef2726cad5abf6ace8082110975cc5385dd2b12db245a8a47b81|
|data/script/N0019.sct|637|e56f26b3b264b6bcc1023115361e01504654553a696c33286a467d705c7cb942|
|data/sprite/np011.ina|2272|952da0bce640114ca8c74b7831535625a55f3160775573b451ad027c2cfd75c8|
|data/sprite/np011.an|33834|be2832c4d97467b6bde55b16eaefca115075eafd3af739ac2038123385e5c99b|

18 header为 `18/合成助手/3/5/0/4/8`，header后9行各7列；19为 `19/合成助手/11/5/0/4/7`，header后8行各7列。固定SHA在发布前核验。既有kind5寻址、np加载、原绘制y-7与40Hz/阈值2/循环暂停机制直接复用T203/T204/T265；本次运行既有 research_npc_art 仅选18/19，13个代码窗口SHA与T265历史fixture完全一致，没有扩展地图或服务研究。

np011只含action0、方向1、layer0、stride6/bank0；24逻辑步分别四步引用0..5帧，flags32、order0、rotation0、aux0、事件全-1，无镜像/合成方向或额外效果。六帧源(x,y,w,h)为 `[-18,-84,31,95]`、`[-17,-86,33,97]`、`[-17,-87,36,98]`、`[-17,-87,37,98]`、`[-17,-87,36,98]`、`[-17,-86,33,97]`。不透明像素2040/2076/2110/2124/2112/2081，逐像素独立source-word decoder核对RGBA与透明度；anchor分别 `[18,91]`、`[17,93]`、`[17,94]`、`[17,94]`、`[17,94]`、`[17,93]`，原y-7仅应用一次。

19为24×50ms加首帧3000ms hold，周期4200ms；18保持16×50ms加3000ms、周期3800ms。首轮无开场hold；沿已有理想25ms模型，不将Windows实际调度与初相称为已验。

已查看19透明图集，六帧均为棕发、护目镜、绿衣人形NPC。18图集与原16/17/28逐字节相同。PNG SHA：18为 `b0c559bb3781b08be8c6fa51c8659b4e0591097f2c0ad923db5499d8c1f6392c`；19为 `17537d79e1464bac013e266993ead82638333e572f641c135bde3f39303337c9`。

## 验证

新增 `tests/assets/test_synthesis_npc_assets.py` 8项通过（0.331s）：原header/来源/身份、18复用、19完整INA引用及受支持视觉语义、全六帧原像素与锚点、24步输入下三周期原counter/deadline模型及边界、旧11完整actor规范JSON/PNG不变、13目录序列化与来源、两新增资源的缺失/篡改拒绝且不发布部分输出。旧11摘要在任何代码修改前冻结，常量来自本次baseline。

既有 `test_npc_asset_mapping.py` 8项通过（0.027s），`test_map023_npc_assets.py` 5项通过（0.297s）。四个旧catalog断言使用新完整输出窄执行4项通过，保留其原actor/PNG摘要与clip断言。合计25项、零失败/错误/跳过。没有全套旧像素解码或默认全回归重复执行。`git diff --check`通过。

旧全集断言只加入已注册资源，未删除或放宽旧像素/输出断言：unit映射及service/skill/NPC251/023资产测试增18/19；`test_npc_assets.py` 原全集还遗漏已在基线注册的39/223，此次一并修正目录清单滞后，未以改期望掩盖像素失败。未新增纯parser unit，因为生产布局路径未改变，既有严格type4缺行/多行/错误填充覆盖复用。

## 产物、复现与里程碑清理

全部必要生成物仅在本树 `var/t674-assets/`：

- `baseline/`：修改前11NPC、14文件；`baseline-hashes.json`包含11完整actor/PNG摘要。
- `output/`：默认13NPC的16文件，即13 PNG加JSON/JS/validation；root更新共享缓存应使用此完整目录并更新自己的manifest。
- `source-evidence.json`：限定18/19的原引用、独立像素词摘要与复用代码窗口证据。
- `test-results.json`：构建、限定研究、8+8+5测试的命令、环境、stdout/stderr/exit。
- `check_legacy_catalogs.py`、`legacy-catalog-results.json`：四个受影响旧目录断言的可复现窄执行；故意不调用会写其它任务var的旧setUpClass。
- `delivery-manifest.json`：上述35文件逐一相对路径/size/SHA及9个交付源码摘要，自身不递归收录；共36必要产物。manifest SHA在交付消息提供。

解释器 `/Users/jun/Repos/lrmm-web/.venv/bin/python`；原根 `CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，同时设置 `LRMM_CLIENT_ROOT`；`LRMM_CONFIG=/dev/null/t674`、`PYTHONDONTWRITEBYTECODE=1`、`LRMM_ASSET_TEST_TMP=$PWD/var/t674-assets`。仅原资源只读与任务树写入经过sandbox升级。builder命令为 `tools/build_npc_assets.py --client-root "$CLIENT_ROOT" --output-dir var/t674-assets/output`。各专项用 `-m unittest discover -s tests/unit或tests/assets -p 对应文件名 -v`；旧窄检查为 `var/t674-assets/check_legacy_catalogs.py . var/t674-assets/output`。完整命令见test-results。

root验收集成后先归档本目录全部36文件并校验manifest，保存必要Git历史，再核任务停用、补丁等价/实际集成、tracked/untracked/ignored无独有成果及无活跃使用，最后清理本树/临时本地分支/附件。不能仅按祖先关系或只保存tracked文件。本任务完成后停工，不自行清理或推送。

## 未验边界

本交付不证明057当次实体存在、可选中/走近、真实75反馈或刷新/断线恢复，也不证明任何服务、经济、随机结果。root负责在现有可玩闭环内完成正常浏览器和合适实服验收。Windows活动显示模式、首次相位、墙钟卡顿补步、GetTickCount回绕沿原限制保留，phase_verified仍false。没有扩展其它NPC或重启已完成区域/服务验证。

## root接入

6e8a84b→1aac1a3顺序集成。root重建13NPC输出与子任务16产物逐字节一致，36必要文件含manifest已归档var/milestone-archives/t674/delivery；manifest及9源码SHA核实。root38项NPC原资源检查2.619s通过、零跳过。初次归档核对命令使用旧manifest字段code_sha256而实际为sources，立即停止；按实际字段复核后归档，没有丢失或覆盖原件。共享manifest先完整135项核对，随后T677结果269加入为136。下一T676正常当前057显示/移动/恢复验收，服务权限未改，工作树保留待真实验收。

root有限资源交付已验收：完整默认5505/210.182s/JS/cache通过，36私有产物完整归档及两提交binary等价核实，bundle验证后树/分支/附件已清理。现有地图实际画面与移动/恢复验证仍在T676，不将资源验收升级为实服或服务权限验收；见generated-pet-preparation-cleanup.json。
