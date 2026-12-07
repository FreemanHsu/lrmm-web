# 猎人 MM 网页客户端

连接现有 1707 测试服的网页版客户端。已通过真实「独立登录 → 切图 → 普通攻击 → 怪物死亡 → 随机掉落 → 拾取 → 背包更新」，无需运行原 Windows 客户端。

浏览器 Canvas/JavaScript ⇄ 本机 Python HTTP/SSE 网关 ⇄ SSH 隧道 ⇄ 现有 TCP 游戏服务。伤害、物品和存档以服务器为准。

[当前任务与运行状态](docs/CURRENT.md) · [功能矩阵](docs/FEATURES.md) · [历史进展](docs/PROGRESS.md) · [架构与目录](docs/ARCHITECTURE.md) · [协议与复现](docs/VALIDATION.md) · [仓库迁移记录](docs/MIGRATION.md)

## 本机启动

本机已有 `config.local.json` 和 `web/` 资源缓存，可直接：

```sh
cd /Users/jun/Repos/lrmm-web
sh scripts/start.sh
```

打开 <http://127.0.0.1:18800>，点击「选择角色并登录」，选择已有角色后点「进入游戏」。启动依赖已可用的 SSH 别名 `mini` 与测试服；启动脚本只建立通道，不启动/修改远端游戏服务。不要同时运行旧项目的网关。等待选角时可点「取消选角」；同一标签页刷新后会自动接回已建立的连接，不会重新登录或重发操作；若浏览器禁止会话存储，点「同步当前连接」手动恢复。「登录默认角色」保留配置角色直入入口。退出时先点「退出并下线」，再在终端按 Ctrl+C。

选角时还可在下方选择空槽并点「准备创建角色」，读取同一连接的服务器模板，查看原版外观、分配初始点数并输入名称。创建提交已接入，专用新角色的首次创建、首次入图及只读存档核对已通过；拒绝与中断分支仍待实服验收。当前仅支持 2–12 位 ASCII 字母和数字名称。准备和返回本身不会创建角色。提交后等待服务器结果及新角色列表，再手动选择进入。每个选角连接仅接受一次创建意图；明确拒绝后可取消选角并重新登录。结果不明时禁止重发，本地 var/character-creation-journal.json 会保留状态，不要删除它来重试。

页面先显示地图：点击地面移动，拖动查看周边；选怪后点「普通攻击」，可勾选「三宠共同参战」。选中地面物品后点「靠近并拾取」。工具栏可打开角色、背包、宠物、NPC 与旅行、仓库、商店和技能等面板；Y 打开角色，I 打开技能。057 可经 NPC 前往111；111 可点「步行前往象牙海岸」到112。正常游玩不需要展开页面下方的「调试与验证工具」。

面板的「收起」只隐藏内容；取消预览只取消尚未发送的选择，已发送的操作不能撤销。每次确认后等待服务器结果，结果未明时用「同步当前连接」核对，不重复提交。同一标签页刷新会接回已有连接；恢复后重新选择操作目标，必要时重开商店或仓库。历史操作记录不代表本次成功，背包、金币、宠物及仓库以重新同步的服务器状态为准。各功能的实服与恢复覆盖见 [功能矩阵](docs/FEATURES.md)。

背包槽位为0–79：点击物品并选择空槽后可「移动整堆」。普通HP药水3704可点「使用1瓶HP药水」回复角色HP，满HP仍消耗1瓶；下方「药水拆分与合并」可选源槽、空槽或兼容药水堆，输入数量后点「确认数量转移」，合并不超过999瓶。使用等待HP与数量同步，转移等待双方槽位同步。普通3704使用、拆分合并及部分断线恢复已有实服证据，其他药物尚未开放。

背包下方的「装备穿脱」可选择「背包装备」或「已穿装备」，查看限制后点「确认本次穿脱」，也可「取消预览」。当前普通装备候选仅5910、6162、9004，仍须满足角色类型与等级等条件；已占用的装备槽需先单独脱下，脱下位置由服务器选择。9004正常穿脱与刷新已有实服证据，未决断线及其他装备机制仍待验。在线外观按服务器实际装备与已导出资源显示，不能把某次角色造型当作固定装备。

打开「商店」，靠近111的「杂货商人」或057的「普通道具商人」，选择商人并点「查看商品」。111目前只开放806染色药单件购买：点「选择1件」查看费用，再点「确认购买一件」；买入不会使用。057普通道具商人可点「出售物品」，选择普通5904–5910中的一件，核对当次收入后点「确认出售一件」；其中5904单件出售、刷新及重登已有实服证据。买卖均等待背包与金币同步；「取消选择」不提交，「关闭目录」或「关闭出售服务」不撤销已发送的交易。其他购买或出售机制仍待接入。

打开「仓库」，靠近057或111的仓库管理员，在「附近仓库」选择目标并点「打开仓库」。存入时点背包物品对应的「存入」按钮；取回时先读取该槽详情，再点「取回」。确认区默认数量为1，可输入源数量范围内的整数，核对物品与数量后点「确认」；非法数量或目的地无法容纳时禁止确认，「取消」不发送请求。仓库与背包双方更新后才确认存取；断线或刷新后等待恢复并重开核对，不重发旧操作。当前普通5904单件存取、硬刷新及部分结果中断恢复已实测；普通8115数量存入、追加合并、部分和全部取回也已通过正常网页实测；普通8115存入和合堆取回的部分结果中断恢复、存入后所选保存字段也已核对；其他仓库机制仍需逐项验收。

同账号仓库共享；「查看开通／扩容费用」只查询报价，需再点「开通／扩容」并确认才提交扣款，完成后重开读取容量。已有40→50格正常扩容与50→60格部分结果中断恢复证据，其他开通／扩容边界仍待验。仓库宠物及其他物品操作仍待接入。

金币存取入口已接入，**正常存取、两种上限拒绝、硬刷新及取回金币单证中断恢复已有实服证据；所选存档核对尚待验收**。打开仓库后可点「存入金币」或「取回金币」，输入正整数金额，再点「确认」；「最大」填入该方向的全部源金币，「取消」不提交。携带和仓库金币各自上限为42亿，超出余额或目标上限时以服务器拒绝为准，界面不会自动减少金额。结果未明时等待重新同步，不重复提交。

宠物面板显示20个口袋槽和原版核心、肖像。通过「召唤宠物」选择可召唤的存活宠物与空出战位置，再点「确认召唤」；「收回宠物」选择出战宠物后点「确认收回」。正常单只召唤、收回、刷新及所选重登状态已有实服证据，其他模式与故障切点仍待验。「口袋移动与交换」可选源槽和目标槽，预览后确认整只移动或交换；HP为0也可整理，双方须有完整同步记录，仅时效不同的宠物暂不支持交换。核心拾取须等待口袋完整同步；战斗后位置不明时先同步，恢复后重新选择地面核心。

宠物面板的「使用宠物复活卷轴」可选择普通8115和符合条件的口袋宠物，预览后点「确认消耗1张复活」。无需NPC或金币，满HP仍消耗1张；单次复活及后续恢复、所选保存核对已有证据。另有工具栏「宠物复活服务」的NPC付费入口，范围和未验收费边界见下文；不能把卷轴验收当作NPC收费已验。

「新手奖励」面板提供已接入的NPC383首次领取流程，先预览再确认；已领取角色不要重复提交或删除 `var/starter-reward-journal.json` 重试。首次领取已有两名专用角色的实服记录，页面分别显示发送记录和可见后态，“可能已发送”不代表到账。合法重复领取仍待实现，长期时效、实际死亡复活、部分失败和完整持久性仍待验证。

## 新环境准备

代码使用 asyncio.timeout，需要 Python 3.11+；当前实际验收为 Python 3.14。构建使用 Pillow，测试还需 Node.js、Playwright 和 Chrome。其他 Python 版本及浏览器兼容仍待单独验收。网关本身仅使用 Python 标准库；当前在 macOS 验收，创建耐久记录使用 POSIX 文件锁，Windows 网关运行尚不支持。

```sh
sh scripts/bootstrap.sh
python3 scripts/setup_local.py \
  --client-root /path/to/original-client \
  --launcher /path/to/original-client/可改账号登陆器.bat \
  --preview-output /path/to/previous/resource-lab/output
```

`--launcher` 可选：它仅从已有启动器导入既有账号。也可复制 `config.example.json` 为 `config.local.json`，填写现有账号并设置权限 `chmod 600 config.local.json`。`--preview-output` 可选，用带 SHA-256 的清单导入本地资源；没有缓存时重建：

```sh
.venv/bin/python tools/build_preview.py
```

完整构建为四张现有地图导出区域配置，供网关和网页同步当前阻挡。只更新地图缓存也可运行
`.venv/bin/python tools/build_playable_maps.py`。原地图057尚未解释的108字节尾部会保留在导出诊断中。

`client_root` 指向包含 `data/` 和 `MixMaster.exe` 的原客户端目录，只在构建/资源解析测试时读取。日常游戏只需要生成缓存和账号配置。也可用 `LRMM_CLIENT_ROOT` 覆盖资源位置、`LRMM_CONFIG` 覆盖配置文件路径。`LRMM_SSH_HOST` 默认 mini，`LRMM_HTTP_PORT` 默认18800，`LRMM_PYTHON` 可指定 Python。

角色装备缓存可单独重建（默认使用已审核历史包所含组合，不读取游戏账号）：

```sh
.venv/bin/python tools/build_supported_avatars.py
```

完整构建 `tools/build_preview.py` 已包含此步骤及已审核 NPC 资源。NPC383可定向重建：

```sh
.venv/bin/python tools/build_npc_assets.py --client-root /path/to/original-client --output-dir web
```

## 检查

```sh
sh scripts/test.sh
.venv/bin/python -m unittest discover -s tests/assets -v
.venv/bin/python tests/browser/test_world_browser.py
.venv/bin/python tests/browser/test_multimap_browser.py
.venv/bin/python tests/browser/test_runtime_browser.py
```

`tests/unit` 无需账号、网络或原始资源。地图/动画测试需要本地生成缓存；`tests/assets` 还需要原始资源。浏览器默认使用 macOS Chrome，可通过 `LRMM_CHROME` 指定路径。

`tests/browser/test_gameplay_*.py`、`test_crosszone_browser.py`、`test_standalone_browser.py` 等是**真实联网集成测试，会移动、攻击、拾取或断开当前测试角色连接**，不属于默认检查。部分历史脚本要求特定起始地图/坐标，运行前读脚本说明。默认检查不会创建角色、改库或调用 GM。专用 `test_character_creation_live.py` 需显式操作权、新鲜空槽证据和一次性创建许可，只用于首次创建验收；已有成功记录后不可重跑。

## 版本管理范围

Git 保存网页/网关源码、构建与测试工具、精选协议样本、历史验收报告和关键截图。原始客户端、生成图集/地图、账号密码、本机环境、持续抓包与日志不入库。`assets-manifest.json` 记录已验证缓存的指纹；`.gitignore` 仅保留手写源文件及精选可复建的小型文字目录；大型生成图集不入库。

当前是本机单测试账号原型，并非公网部署版本。外观、技能和其他边界见进展文档。

原版核心与肖像资源可单独重建（只读客户端资源，不依赖临时服务端反汇编）：

```sh
.venv/bin/python tools/build_core_icons.py --client-root /path/to/original-client --output web/core-icons
```

完整资源构建已包括此步骤；构建检查原文件指纹并列出缺失，客户端资源不匹配会拒绝生成。核心图片缺失时页面明确提示待加载；默认检查会明确跳过对应源像素测试，不能算作通过。

「技能（I）」或 I 键打开角色技能列表，名称与描述来自1707原资源，等级、投入点数、可用SP和当前MP来自服务器。当前可施放5级治愈术给自己（70 MP，满HP仍消耗）和1级回避术给自己（7 MP）：先选择，再施放，也可取消选择。回避术可通过057光荣石碑的NPC对话学习，在「学习技能」面板预览费用并「确认学习」；已学技能可在技能面板选择单项、输入SP并「确认分配 SP」。回避术学习、单项SP分配、固定自用施放及部分断线恢复已有实服证据，其他学习分支、施放目标、宠物技能与快捷栏尚未开放。输入框内 I 键不触发。已跟踪的小型原文目录可复验：

```sh
python3 -B tools/build_skill_catalog.py --script-root /path/to/original-client/data/script --check
```

固定5级治愈术的原施法动作、ef140特效和音效95缓存可独立重建：
```sh
python3 -B tools/build_selfheal_assets.py --client-root /path/to/original-client --output-dir web/selfheal
LRMM_CLIENT_ROOT=/path/to/original-client .venv/bin/python -B -m unittest discover -s tests/assets -p test_selfheal_assets.py -v
.venv/bin/python -B tests/browser/test_selfheal_presentation_browser.py
```
仅当前会话服务器完整确认后播放；旧结果和刷新不重播。地图下方「游戏音效」与音量是本地偏好，默认静音；浏览器音频限制不改变技能结果。动作只覆盖当前已支持的type0实际装备组合，其余类型仍待资源验收。静态源计时/RGB565规则已有证据，Windows逐帧/输出设备延迟未测。最后一条是完全离线的真实Chrome合成事件检查，不是实服施放。

创建准备资源可独立重建（替换原资源路径；不连接测试服）：
```sh
.venv/bin/python tools/build_character_creation_preview.py --client-root /path/to/original-client --output web/character-creation
.venv/bin/python tools/build_character_name_policy.py --client-root /path/to/original-client --output web/character-name-policy
```
完整build_preview已包含两步。名称当前仅支持已核验ASCII字母数字子集，完整原版名称输入仍在实现。

「宠物复活服务」可选择057地图两个「合成助手」或「恢复宠物」，靠近后点「查询服务」。窗口显示费率和当前宠物费用；仅16、35、38级的已核验报价范围可选择符合条件的口袋宠物，预览后点「确认付费复活」，或点「取消预览」。「查询服务」和「关闭窗口」不扣款，确认后等待金币及宠物状态同步。支付入口已接入，真实查询与费用显示已验，**NPC实际收费复活、拒绝及中断仍待实服验收**；不估算未支持等级的费用。

回避术（固定1级自用）原表现缓存可独立重建：`python3 -B tools/build_evasion_assets.py --client-root /path/to/original-client --output-dir web/evasion`。总构建也包含此项；原稀疏RGB565写入和0088.wav由源指纹校验，不改原文件。功能/实服验收状态仍以docs/FEATURES.md与CURRENT.md为准。
