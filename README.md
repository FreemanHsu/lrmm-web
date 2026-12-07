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

打开 <http://127.0.0.1:18800>，点击「选择角色登录」，选择已有角色后点「进入游戏」。启动依赖已可用的 SSH 别名 `mini` 与测试服；启动脚本只建立通道，不启动/修改远端游戏服务。不要同时运行旧项目的网关。等待选角时可点「取消选角」；同一标签页刷新后会自动接回已建立的连接，不会重新登录或重发操作；若浏览器禁止会话存储，点「同步当前连接」手动恢复。「登录默认角色」保留配置角色直入入口。退出时先点「退出并下线」，再在终端按 Ctrl+C。

选角时还可在下方选择空槽并点「准备创建角色」，读取同一连接的服务器模板，查看原版外观、分配初始点数并输入名称。创建提交已接入，专用新角色的首次创建、首次入图及只读存档核对已通过；拒绝与中断分支仍待实服验收。当前仅支持 2–12 位 ASCII 字母和数字名称。准备和返回本身不会创建角色。提交后等待服务器结果及新角色列表，再手动选择进入。每个选角连接仅接受一次创建意图；明确拒绝后可取消选角并重新登录。结果不明时禁止重发，本地 var/character-creation-journal.json 会保留状态，不要删除它来重试。

页面先显示地图，右侧是战斗与拾取。上方可登录、同步当前连接、退出或跟随镜头；背包、宠物、NPC与旅行、商店等从工具栏打开。面板的「收起」只隐藏内容，已发送的操作仍等待服务器确认，重新打开即可查看结果。技能仍可用 I 键打开；模拟断线、离线回放和研究控件在页面下方「调试与验证工具」中，默认收起。

选怪后点击「普通攻击」；可勾选三宠共同参战。选择地面物品后「靠近并拾取」。背包编号为原协议 0–79；点击物品、选择空槽后可「移动整堆」，也可取消选择。等待服务器双槽确认，断线会重新同步且不重发。装备仍只读。宠物口袋显示20槽原核心图标，点击可看原版肖像；战斗后若位置尚不明确，首次核心拾取先同步，恢复后需重新选择。这是当前待消除的交互差异。当前type0角色按9315武器/9001铠甲的真实资源组合显示，其他组合尚未导出时明确提示；颜色、光效、坐骑尚未完整还原。057 经 NPC 到 111；111 可点「步行前往象牙海岸」跨服到 112。

商店目录已提供正常操作入口：靠近地图111的「杂货商人」或地图057的「普通道具商人」，在「商店目录」中选择商人并点「查看商品」。目录显示服务器提供的商品、基础价格和税率原值。地图111的杂货商人目前仅开放已核验的806染色药单件购买（100GP）：点「选择1件」查看确认，再确认购买；取消选择不会扣款。其它商品和出售尚未开放。购买结果以背包新增与金币同步为准，结果不明时等待恢复，不重复购买。点击「关闭目录」可隐藏窗口，等待中的旧回复不会重新打开。断线后等待同步并手动重开，不自动重复请求。当前实服验收状态以 [功能矩阵](docs/FEATURES.md) 为准。

普通HP药水3704还可在背包下方「药水拆分与合并」选择源槽、空槽或兼容药水堆，再输入数量并确认。空槽拆分会保留源堆；合并后不超过999瓶。预览只说明计划，实际数量等待服务器双槽同步。拆分合并不使用药水；已通过拆1、重登、合回、重登和只读存档核对，断线中途等分支仍待验。

专用角色1707120701已完成一次NPC383首次奖励领取，取得12个物品槽和六只随机宠物；后续重登与选定存档字段已核对。该角色的首次领取已结束，不再执行首次领取测试或删除 `var/starter-reward-journal.json` 重试。页面分别显示发送记录和可见后态，不能把“可能已发送”当作到账；结果不明只同步或正常退出重登。当前仅支持该专用角色首次领取流程，原版合法重复领取仍待实现；长期时效、实际死亡复活、部分失败和完整持久性仍待验证。

宠物面板的「口袋移动与交换」可选择源槽和目标槽，先查看预览，再点「确认整只移动」或「确认交换」。空槽接收整只宠物，占用槽交换双方，HP为0也可整理；取消选择不发送请求。双方必须有完整同步记录，仅时效不同的两只宠物暂不支持交换。发送后等待服务器完整确认；冲突或结果不明时点「同步当前连接」，不要重复提交或交换回来尝试撤销。

当前已实测专用角色口袋0→空19一次移动、本地预览取消、正常退出重登与选定SQL字段核对，证据见 [T300存档记录](docs/tasks/T300-pet-pocket-save-driver.md)。随后槽19↔3占用交换的正常请求、完整双方记录及正常退出也已实测；交换后的正常重登和选定SQL字段核对也已通过（T308-02/T310）；真实拒绝和中断恢复仍待验收。召唤和收回按钮已接入，真实操作仍待验证；复活窗口目前只查询服务费率，不提供付费复活。具体限制以功能矩阵为准。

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

技能按钮或 I 键打开角色技能只读列表，名称与描述来自1707原资源，等级、投入点数、可用技能点与当前MP来自服务器。输入框内I键不触发；当前仅接入5级治愈术给自己（70 MP，满HP仍消耗）：先选择，再施放；取消选择不会发送。学习升级、其他施放目标、宠物技能与快捷栏尚未开放。已跟踪的小型原文目录可复验：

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

“宠物复活服务”窗口可选择当前地图的已核验服务，查询费率并关闭窗口。当前仅接入057地图的两个“合成助手”和“恢复宠物”；具体目标必须在服务器可见范围内。此窗口尚不提供选择宠物、扣款或实际复活，查询和关闭不会消耗金币。原图像资源及真实服务回复验收状态见功能矩阵。

回避术（固定1级自用）原表现缓存可独立重建：`python3 -B tools/build_evasion_assets.py --client-root /path/to/original-client --output-dir web/evasion`。总构建也包含此项；原稀疏RGB565写入和0088.wav由源指纹校验，不改原文件。功能/实服验收状态仍以docs/FEATURES.md与CURRENT.md为准。
