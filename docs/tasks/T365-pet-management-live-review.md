# T365 — 正常召唤/收回实服工具独立审查

2026-12-07，HEAD观察值`a7c26223988a0f956d74dc1bd95661d7f429cbc9`。**本次有限审查未发现P1/P2阻断或危险重发路径；仅工具准备审查通过，不是召唤/收回实服验收。** 只新增本文，未修改代码/tests、未提交、未访问网络/18800/SQL/凭据/进程/共享缓存。

## 审查对象与冻结字节

完整阅读T359工具、其harness、T359任务文档以及T363共享关闭helper；对明确的pending收据/目标字段/UI文本疑点，仅窄读现有PetRecall/PetView/PetUI实现，没有重做原版研究。交付前再次核对下列SHA：

| 文件 | SHA256 |
|---|---|
| tests/browser/test_pet_management_live.py | a7652a9aeb2c02770e53ae73fbb90e03e4022fe6801305569fce3d109c736c8f |
| tests/unit/test_pet_management_live_harness.py | 87da47a63be2b7203c578ae17c487322cacd0c9d828c2dbdc19837fb038cc3d0 |
| docs/tasks/T359-pet-management-live.md | 52f27f9ef4340830db1f6bf3657a92e3c04d81b0ae572b29d7ddc4e3856abd50 |
| tests/browser/test_starter_reward_live.py（T363） | 697e72aa0f9bae7b5e8c582d713f0e3bfd1d15d4cb09db324349bd067ff59710 |

## 请求、结果与完整资产

- HTTP游戏操作只允许指定回环地址下的正常login/select、一次summon、一次recall及logout；异常lobby cancel与logout共享close预算。召唤只口袋1→出战0，收回只出战0，完整来源必须与当前snapshot一致；request_id不得复用原卷轴或已记录管理请求。预算在转发前消耗，未知投递不能再次发送。
- 正常DOM选择/取消先核零POST；正常确认后，必须有同request_id/source_generation的严格confirmed收据和实际8F/BC证据，才能允许recall。收回必须有53/8E/完整67及confirmed，当前首空目的槽0；没有额外移动回槽1的动作。
- 明确90拒绝要求来源/全资产不变、精确rejected收据、一次90且无8F/BC转换；记录`outcome=level_rejected`、`bounded_management_confirmed=false`，不发送recall。其`status=observed`只能解释为观察到拒绝，不能报告可玩召唤收回成功。
- 重登前像比较所有非会话公共资产；目标新67仅允许已证T215状态/HP/MP变化，六宠完整120B重新解析，未把generation/hash当永久身份。管理过程中其它五宠、背包完整行、装备、角色、位置、金币、技能、任务及完整屏障严格不变。目标允许实际BC stats/synergy与已证收回budget/time差异，并同时要求冻结生产观察器的有序权威收据；不是只凭目标槽占用或累计计数宣布成功。
- 正常reload后明确点击`#live-refresh`接入当前连接，不登录、不resync、不再次发游戏动作；重新核完整资产/收据及管理动作计数不增加。正常关闭后还核原奖励operation与最终POST序列，运行前后源码、HEAD及实际静态响应bytes冻结。

## 异常、清理与敏感信息

响应失败先保留同owned/epoch/retry0/name/type/map的最后公开资产、operation和计数，不要求ready，不把UI失败升级为正常成功。cleanup首次GET以及传给共享helper的每次owned_read都会重新核固定owner；config读取后的替代角色/type/map/epoch/retry被拒绝，不接管或关闭替代会话。归属无法证明或close不明则failed/root_action_required，无重连或重发。

复用T363的4MiB有界config读取，token只驻留认证代码内；错误保留类型/代码/源码行，不记录原异常文本或认证头。截图只自有召唤/收回面板。共享helper已有T363 5项边界与13项关闭检查，本次不重复运行；T359的17项测试为作者运行记录，本审查完整阅读而不冒称再次运行。

## 历史证据组合独立检查

实际只读下列脱敏归档并独立核SHA，然后调用T359纯`validate_prior`和`validate_continuation`，未调用main/Run、未读取runtime或配置、未执行任何HTTP；设置`PYTHONDONTWRITEBYTECODE=1`。

- `consumption/report.json`：`045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d`。
- `close.json`：`f475aa81c00ada0fd364155fb3a1bf6e1e1eb9beef60ba61031de946fd5e1828`。

组合门禁通过，保留原status=failed、关闭status=observed、offline_epoch40、retry4、browser_refresh_verified=false、consumption_repeated=false。没有把旧retry改零骗过验证器，没有把T354原失败覆写为成功；T359另要求root明确fresh且当前retry0。历史Git-source全树检查已由T359作者/root完成的证据复用，本次不重跑数百历史blob核验。

## 明确范围

root正在准备的T364空闲修复不在本次审查内，必须以实际冻结加载来源和最终运行报告为准。现有磁盘korea不是召唤成功证明。T359若遇到未明/冲突、资产变化或超时，应保留failed及最终观测，不以重跑取代原记录。

## T366只读观察增量审查

root追加正常refresh后、logout前约105秒GET-only在线观察；只审新增`observe_online_quiet`、总deadline固定加120秒、normal调用位置和三个针对测试，不重看/重跑整体工具。初版工具SHA `d30d17365b293219b510a59c2c1472b070070a7c1f0e52b586d8c41a796e0ce9`，tests `70f1ed73376284098ec9c793791679bd88ba131c884f5d23c1b45a34fc57cc6a`。

初版发现P2计时证据缺口：start在首次GET前，而first_counts在GET返回后，可能把尚未观察到计数的时间算作静默。最小离线复现沿现有quiet_fixture，只在首个state()令注入monotonic增加6秒；最终elapsed105、首样本elapsed6，真实首末计数观察区间99秒，却得到pure_zone_silence_verified=true。没有真实等待或网络，未改测试。已通知root与作者，以首次有效样本作为观察起点修正，最终复核见后续记录。

除此之外，该段保持只GET `/api/state`与最多5秒普通browser等待、最多32样本、固定360秒整体预算；检查同epoch/retry0/ready、完整最终资产、operations、单调计数、除zone空心跳外发送计数不增及零POST。先保存最后owned观测再验证，失败继续既有cleanup。Zone接收计数增加单列`online_with_incoming_traffic`，不冒充纯静默；没有公开last_rx就明确false/null。该观察不是任意断线检测或远端活性证明。

**T366 P2修复已独立复核，无剩余阻断。** 作者把观察起点移到首次完整GET返回时，在capture/save之前读取monotonic，并另存request_start、first_sample和preflight_delay。重新运行本审查原最小复现：首GET耗6秒后，首样本elapsed0，后续完整计数观察105秒、总耗时111秒，zero_post=true。只执行这一有针对性的纯mock复现，没有重跑作者21项或root默认套件；没有真实等待/网络。生产整体deadline仍固定360秒。

T366最终停写字节取代上方初版工具摘要，原T365审查其它结论保留：

| 文件 | SHA256 |
|---|---|
| tests/browser/test_pet_management_live.py | 14a7bc2ce0247e9ec59ebce5d790a3fc6c5b820ea1bfacc19593ec2d84fbc08e |
| tests/unit/test_pet_management_live_harness.py | 1a1cd6d4963effd0c3ee4be0d5b0e34699c5d6ef1e72db22d0d477b5c459f761 |
| docs/tasks/T359-pet-management-live.md | b9c51ff6fc382b46b19b7151d55b135ecfdf910e770efd181d7dcb92a21b6211 |

本审查未证明真实8D/8C被接受、真实管理顺序、原始网络抓包、数据库保存、Windows对照或任意断线耐久；确认顺序依赖冻结观察器，计数本身不证明顺序。用户资产授权不取消当前真实操作仅root及不重复8115消费的边界。交付单位仍为玩家正常入口、服务器权威结果与异常闭环，不重启已经完成的区域/奖励/交换/报价验证。
