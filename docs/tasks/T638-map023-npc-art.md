# T638：023 NPC39/223 原版外观资源接入

2026-12-08。基线 `cbb05a8684e8f0624f6cd94a304f058a0a0050b3`；任务树 `/Users/jun/.codex/worktrees/t638/lrmm-web`，分支 `codex/t638-map023-npc-art`。本交付仅离线 builder、专项及独立产物，待 root 集成与实际地图验收。T637 主树未提交报告只读使用；未修改旧报告、游戏规则、生产 UI、gateway、配置、原客户端或共享缓存，未执行网络/实服/API/SQL/浏览器/服务进程操作。

## 实现

`tools/build_npc_assets.py` 将39「守城队长」与223「爱卡」加入默认注册，输出 `npc:39`/`npc:223`，分别保留原 SCT 身份、名称与源 SHA。共用已审核210的 `NP005_FILES` 固定INA/AN摘要，无数字怪物key别名。原来源：

| 来源 | SHA256 |
|---|---|
| data/script/N0039.sct | bc9b437ad800960c288d01403c47245a809ace4ade3c5b3ec6068acb7d5b79a5 |
| data/script/N0223.sct | c0b742e6dd6a5699dc8b30d4f4d0ed012c9c74da6139edd80e24c69106a6c2e9 |
| data/sprite/np005.ina | bab55a3ff60f72ef93523be10ea1c8b15bec5fa932430729d9bd4f234cbb8695 |
| data/sprite/np005.an | 4c4aec91fa64b0372fe4c72f15d12eafcc3b62bf47206d672e1b48ebb584cc37 |

39仅接受 `resource39/type8/count1`，恰两行body、每行七列、首列非空、后六列空；其它type8身份、计数、行数、空首列及错误填充均拒绝。223沿既有type51/count0/无body路径。源文件还必须通过固定SHA验证后才构建，不以纯parser接受表示未知SCT获准。资源注册不开放两NPC的任何服务权限。

新增纯unit `tests/unit/test_map023_npc_layout.py` 与 `tests/assets/test_map023_npc_assets.py`。root追加明确授权后，仅将四个旧测试中的全集断言纳入39/223：`test_npc_asset_mapping.py`、`test_service_npc_assets.py`、`test_skill_npc_assets.py`、`test_npc251_assets.py`；其余旧映射、像素、产物断言原样保留。

## 专项结果

- 新布局纯unit 4项通过（0.002s）：已知39严格布局、其它type8身份拒绝、body数量/填充/空行拒绝、223无body及两者header身份/形状/字段界限。
- 既有纯NPC映射8项通过（0.025s）：命名空间、全集、纯导入不加载配置/Pillow、旧布局及不支持的视觉语义拒绝。
- 新原资源专项5项通过（0.277s）：原SCT/header/固定摘要、独立身份/名称/来源、与210图像字节及全部textures/anchors/clips/refs/timing等价、九旧NPC完整actor规范JSON摘要及PNG字节摘要不变、默认11资源序列化与变异/缺失拒绝且不发布部分输出。
- 三个改动的旧asset全集断言使用本次独立产物直接执行，3项通过；保留其旧actor/PNG摘要及静态clip断言，没有全量重跑旧像素解码。
- `git diff --check` 通过。没有默认全套回归或任何实服成功声明。

两新图集和210的PNG SHA均为 `bd459de3f6e35a8eced2620b85369c89c13dafada50d006560dc73b3c49f841d`。六纹理、单方向、18×50ms INA步加3000ms原模型loop hold，周期3900ms；首帧anchor `[22,126]`、余五帧 `[22,125]`，placement `[0,-7]`。直接复用已有np005解码证据，没有再次进行全NPC/全地图像素研究。

首次未升级sandbox的baseline构建在创建任务树var时被系统拒绝，未发布产物；随后按root授权升级仅任务树写入并成功。旧断言的独立记录器初次缺`writeln`导致记录器异常，补齐后仅重跑这三项成功；该异常不是生产/资源测试失败。

## 产物、复现与里程碑清理

全部必要产物在本树 `var/t638-assets/`：

- `baseline/`：修改前cbb05a8九NPC的12文件，`baseline-hashes.json`保存其完整actor/PNG摘要；新专项中的常量从这次冻结生成。
- `output/`：11张PNG及 `npc-assets.json`、`npc-assets.js`、`npc-assets-validation.json` 共14文件。root接入应使用该完整输出，公共assets-manifest由root维护，本任务未改共享manifest。
- `test-results.json`：构建及4+8+5专项的命令参数、stdout/stderr、exit；`check_legacy_catalogs.py`与`legacy-catalog-results.json`为三旧断言可复现窄检查。
- `delivery-manifest.json`：相对上述目录的30文件逐个size/SHA256，以及7个实现/测试源码摘要；自身不递归收录。manifest SHA256：`3a96f6d9a1553eca26bf65013a3ddf183b4ea9235a3b08e4f34d0e0e63252a4e`。

明确环境：`LRMM_CONFIG=/dev/null/t638`、`CLIENT_ROOT=/Users/jun/Documents/lrmm/client-test/猎人mm客户端`、`PYTHONDONTWRITEBYTECODE=1`；Python `/Users/jun/Repos/lrmm-web/.venv/bin/python`。builder用显式 `--client-root "$CLIENT_ROOT" --output-dir var/t638-assets/output`。三个测试分别使用 `-m unittest discover -s tests/unit -p test_map023_npc_layout.py -v`、同目录 `test_npc_asset_mapping.py`、`tests/assets/test_map023_npc_assets.py`。旧窄检查运行 `var/t638-assets/check_legacy_catalogs.py`，该脚本也显式设置 `LRMM_CLIENT_ROOT=CLIENT_ROOT`，不会读取本地配置。

完成后停工，无活跃服务或子任务。按每里程碑清理规则，root验收集成后先复制本目录（包含manifest），逐个验证30文件及manifest、保存必要Git历史；再核补丁等价/实际集成、clean且无独有成果及无人使用，然后清理本任务树/临时分支。不能只依据祖先关系或只保存tracked文件；当前产物尚在本任务树，未由本任务删树/分支或推送。

## 明确未验

root仍需把产物接入现有地图，在合适的023真实任务中使用当次服务器新鲜实体确认39/223的绘制、名称、普通选中/走近及真实75移动反馈，刷新/恢复以新快照核当次实体。没有浏览器绘制像素、真实移动/刷新/恢复、NPC服务、经济或随机结果验收。Windows实际初相/时序/显示模式、全动作/效果等原有边界继续保留；不能把两资源构建通过当成实服视觉完成，也不重启已完成任务2或重跑旧采集链。

## root集成

7ba6647→f6c639d，root实际重建主web11NPC输出与独立产物14文件逐字节一致，全部124缓存项hash核验。根审4布局/5原资源专项通过，skip0；原九NPC完整输出不变。新资源测试默认改用decode已有配置的原目录，保留CLIENT_ROOT显式覆盖，临时输出沿LRMM_ASSET_TEST_TMP，不依赖本机固定路径/已退休任务树。31必要产物已归档主var/milestone-archives/t638/delivery并逐项核manifest。实际新鲜实体/正常移动与恢复交T639准备，仍未冒称实服通过。

T639冻结bd1bf97已真实验证两NPC正常显示/选择、移动反馈/刷新/恢复，root目视两恢复图；见evidence/t639-root-verification-01.json。本原图子范围已验，业务权限和Windows完整时序保留。T638必要31文件与完整bundle已归档，工作树/临时分支/附件按里程碑清理。
