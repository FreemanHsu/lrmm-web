# 11B03 · 恢复实玩与自然成长

由主会话在本树根目录操作。仅支持 [lab.py](../lab.py) 指纹表内的独立 IPv6 回环候选。复用 [v0.10 单号路线](../../v010/play/route.py)、[原始计时判据](../../v010/play/timing.py) 和真实 Chrome 普通控件，保持历史验收入口、路径和时长限制。分发包与 PG 启停、建号、备份、恢复、核账由主会话另行处理。只从合成账号私有文件读取凭据。启程前按账号摘要查只读账本，空号必须从未登录，恢复号的初始角色与退出回执必须匹配源记录。任何失败保留原记录，核清后另用全新合成号或恢复副本，禁止复用已有进度凑时长。

## 运行

源安装示例名为 rc5，新安装为 restore1。两号组 restoreplay 在源安装预建，两个普通账号都为空。四号组 natural 另建，所有账号均为空。新安装需要保留源两号组的合成凭据，由主会话放到新安装对应的私有组文件。以下命令逐个执行，不在两个副本同时开放写入。

```sh
.venv/bin/python -B -m server.acceptance.client11.progression.main rc5 restoreplay seed
# 源端停写、备份、恢复至新集群和核账完毕，再在新安装执行
.venv/bin/python -B -m server.acceptance.client11.progression.main restore1 restoreplay restored --prior "$SEED_OUTPUT"
# 另一个四号组，安装选择该组实际所在的获准独立世界
.venv/bin/python -B -m server.acceptance.client11.progression.main "$INSTANCE" natural lv50
.venv/bin/python -B -m server.acceptance.client11.progression.main "$INSTANCE" natural sample1
.venv/bin/python -B -m server.acceptance.client11.progression.main "$INSTANCE" natural sample2
.venv/bin/python -B -m server.acceptance.client11.progression.main "$INSTANCE" natural sample3
```

- `seed` 只登录 A，用 0 号模板建角。领取 1000 绑定 GP、两种各十瓶绑定药和一张绑定回城卷轴。版本 2 后保存并退出。B 保留空号。输出在 `var/client11/progression-*`，后续 `--prior` 使用本次完整输出的绝对路径。
- `restored` 核对源与恢复安装的包、规则、不同 PG 系统号、正式备份元数据和实际 dump 摘要。采用恢复时主会话写入同层私有文件 `<恢复安装名>-source.json`，权限 0600，字段为 `archive`、`sha256`、`source`、`system_id`、`package`，其中 system_id 指新集群。源备份须留在原安装的 `var/s1/candidate/backups/<archive>`。核实 A 的角色与资产精确一致、原退出请求号和保存版本落库、登录代次恰好增加一后，由 A 组队，B 独立建角入队，依次退出并解散。B 随即下线。A 在同一次登录中刷新页面、模拟浏览器断网 1.8 秒并恢复，核实原代次与资产后再开计时。保留 A 单份时钟、单角色、单文档、一次登录，净活跃至少 7200 秒。组退、刷新和断网均不计入这 7200 秒。
- `lv50` 仅用全新 A，上线后建模板 0，走 1、401、2、138、139、201、202 和三宠路线。要求自然达到 Lv50，三宠存活出战，七任务完成。时间与恢复号分开记录。其他模板 1、2、3 分别使用 B、C、D，穿相应武器，要求自然 Lv3 或以上，且交付 1 和 401。在同一地图同时跑多号会争用同一怪物，应另选独立时段。
- 计时中每 900 ms 观察画面可见控件，仅就绪、相邻同身份同页面、主机与浏览器间隔均不超过两秒且有有效变化的操作窗口获计时。跨断流片段、休息和刷新等待不计。预选怪的暂停另记为墙钟，包含查找控件耗时。可信点击为浏览器收取的自动化控件点击，不能折算人工操作时长。达到停止条件后再刷新核账、保存和退出。遇异常先用原请求号核账，禁止把分次登录相加。
- 在对应运行输出目录创建空文件 `STOP` 可在当前动作完成后保存下线。只写停止标记，不生成通过结果。敏感截图、账目、活动采样和操作日志只保存在私有目录。

## 复核

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.progression.test_progression server.acceptance.v010.play.test_timing
.venv/bin/python -B -m server.acceptance.client11.progression.verify "$OUTPUT"
```

`saved.json` 记录本次退出请求号、会话版本、保存版本和角色资产版本。退出后按账号摘要、角色号、租约、代次和回执再次读账。`seal.json` 是本次关键文件的 SHA-256 清单，恢复记录还绑定源 seed 清单，复核会递归重算。它用于发现缺失和变动，不提供外部署名。`verify` 要求完整清单和结果同时存在。

按 `run.json`、`confirmed.json` 定位包、脚本、集群及规则，按 `network.jsonl` 区分主角色和陪同角色的登录、请求号、响应与代次。恢复号另有 `restore.json`、`party.json`。用 `connection.json` 对照计时起点，`duration.json`、`activity.jsonl`、`levels.jsonl` 和 `events.jsonl` 复算本次登录，核时间顺序、排除时段、等级门槛、模板与装备、任务交付、击杀与累计经验、红晶扣除和资产终态。无服务端账本核对、停写复验及后续恢复证据时，不能单凭普通网页结果签署整个 11C02。
