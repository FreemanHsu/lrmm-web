# 客户端十一 · 联调和发布演练

[执行记录](../../docs/tasks/CLIENT-11.md) · [逐项表](../../docs/evidence/client-phase-11/matrix/README.md) · [主线基准](v010/MAIN.md)

## 11.0 基线复现

2026-12-17 主会话，macOS 27.0.1 arm64，Go 1.27.4，Python 3.14.4，Playwright 1.65.3，Chrome 159.0.8154.107，PG 17.12。两树各按 MAIN.md 核对复制前后 SHA 和 Git 跟踪文件。自研缓存 926 项，原服缓存 870 项。两份历史包各 562 项均验过。原包只作对照。离线模块验证、`server/contentctl check`、`server/deploy/package "$PWD/var/base"` 后以 cmp 核清单，输出与 131f3a0b 归档一致。8 项差异仍限 MAIN.md 所列共享页面。

|基线对象|实际值|
|---|---|
|清单 SHA-256|096db8e984ab1d12324fa5b1dc465c20b1f1b3810705b9477d9103800f1b03ad|
|程序 SHA-256|4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d|
|内容 ID|dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa|
|schema 与规则|15，版本 1，摘要 5b01ed8239db91e2c4226c60aee29fa7bda4deaac6760182f9b6429f71503a18|

在私有 `/Users/jun/Documents/lrmm/c11lab/base` 复制新包，prepare、control init、start、status、monitor。空库零角色。工具命令结束后后台应用退出，核实 PID 已消失且专属库存活，无监听后改用 control foreground。游戏 [::1]:18974，管理 127.0.0.1:18975，无 network.json。PG 仅该安装 Unix socket 55437。[安装校验](client11/lab.py)核程序、清单、PID、集群、规则。每组通过独立管理页 operator 预览、确认建号，核审计记录。

## 11A14、15、16、22 基线子集

[三端命令](client11/party/README.md)。两轮均为不同新号，真实游戏页各 3 个隔离 Chrome 上下文，分别登录建角和组队。两人领取、派宠、接 401，同行到 003 攻击琥珀球，个人获碎玻璃，回 057 交付各扣一片并加 12 经验。双方报价 3 与 1 GP，取消不改资产，另单成交。双方各得唯一对应确认号回执，版本各加一。第三端检查社交读取、公开事件与可见控件，无私聊、队频及交易私有数据泄出。双方分别退出，在新上下文重登，核对位置、物品、宠物、401、余额与操作记录。

|私有记录名|共同获益击杀|第三端帧|A / B 最终 GP|A / B 经验|A / B 拾取|A / B 宠数|A / B 玩法回执|
|---|---:|---:|---|---|---|---|---|
|party-s3awvwdm|2|95|1010 / 1014|15 / 15|1 / 1|1 / 1|19 / 23|
|party-jv6iqtf_|3|97|1016 / 1020|17 / 16|2 / 3|1 / 2|25 / 31|

第二组双锁后断流重连未成交，过期接受返回 409 且未提交。新单的最后确认已由服务受理，浏览器主动丢失该响应，双方收到唯一回执。按原请求号比对刷新与重登，未另发成交。运行 `.venv/bin/python -B -m server.acceptance.client11.ledger base 记录名`，只读核对结算、原始掉落归属、拾取、GP 守恒、奖励、实例、版本、交易两侧及回执，与上述结果相符。日志、操作号、截图留本树 var/client11。此处未验 180 秒报价失效、宠物及装备转手或最终包。

## 11C01 基线预演

[命令和约束](client11/upgrade/README.md)。主会话执行 upgrade.run base，记录 upgrade-eg649m8j。同一自研合成 v0.9 输入，两次独立升级 5.860、5.489 秒，第三个空库恢复旧快照 1.597 秒。三簇均已停。8 账号、6 角色、2850 GP，33 表对照，schema 13 → 15。每次读回 30 份旧回执，9 次同摘要重交，9 次改摘要冲突，未多记业务。未涉及 1707 或真实存档。新资产及写后增量需另验。

## A5 三端社交子集

沿用 11.0 版本和环境。主会话执行 [social.main base social1](client11/social/README.md)，玩法线独立检查 social-nk_43t3v。三空号，七次登录。40 个网页请求逐个对应，36 次成功，重名 409 一次，拒陌生、屏蔽、移出后在途发言各被 403 拒绝。三端重登分别可读 7、7、2 条消息。转让后原会长成为成员。公会及好友保留在隔离库。尚须复测候选及恢复后存档。

## 中间包和采样准备

- 18fb50d9，rc1 清单 777b28dc80e7222fb26238357404819096b591e4e1324eacc5e79a42ac5f17dc，主线后 6 项网页变动，已在新根初始化。未用于签收。
- c2f51c0e，rc2 清单 072d7505370d878aa8245ced613871d902f5e7763882ca3beba36f83cb413755，主线后 7 个网页文件变化。两次均 562 项、程序和内容与上表相同。主会话跑重制、地图、音频与管理页 Node 118 项通过，未跳过。原服离线树 131f3a0b 专项和默认均成功退出。默认 Python 报告 9858 项含 8 跳过，JS 另有 1 跳过。
- [性能采样](client11/performance/README.md)使用基线安装独立 050 预置，fixture-u3du2iw5。第一次短测未满足 60 Hz，第二次双人短测仅确认 16.7 ms 中位数、两种追击、三宠负载和 6 次切图。真实后台另测。预置脚本以哈希固定 S8-B 输入，临时 Go overlay 绑定当前专属 PG 系统号，不改归档源码。不能作为自然成长证据。
- [桌面](client11/desktop/README.md)、[成长](client11/progression/README.md)、[工坊](client11/workshop/README.md)与性能统计合计 20 个自动化辅助单测通过。实际逐项验收另记。

### rc2 升级与 A、D 驱动复核

主会话在 rc2 执行 `upgrade.run rc2` 及 `upgrade.run rc2 --review upgrade-w_zrk_p7`。合成输入 38f972e900f4fa1e46fed304438d19de5acb4e223d3594688e9997af52dcfe95。升级两次 6.245 和 5.993 秒，第三簇读回旧档 1.793 秒。各簇已停。33 表、42 项核验、角色数、GP、旧操作和冲突结果与基线预演一致。此项只覆盖该输入。18fb50d9 离线树专项和默认退出 0，默认 Python 9858 含 8 项跳过，后续修复另跑。

玩法线的[五段与多人路线](client11/bands/README.md)和验收线的[增量专项](client11/extension/README.md)由主会话运行 `unittest server.acceptance.client11.bands.test_bands server.acceptance.client11.extension.test_extension`，13 项通过，包含三份内容的编译及相互差异检查。这里只验证工具，尚未以此签收真实场景。验收线复核 c2f51c0e 冷却、快捷键与停止路径，定向 Node 26 项通过。

### 11C02 停写、凭据与核账

主会话在独立安装核实身份、完整清单、规则、PID 和空闲租约。先跑 [seed](client11/progression/README.md)，再从本树根运行 `.venv/bin/python -B -m server.acceptance.client11.recovery 源名 新名 restoreplay`，必要时追加同源普通玩家组。两根须事先登记同一摘要，新名使用未占用的 restore 或 withdraw 加正整数。程序执行停服与单独起库、备份、空集群恢复、验签、独立安装采用、核账、关库及写前退回源库的只读核查。源和目标最终都停机。任一步异常先查明归属与写入，保留两端，不自动重放。

业务 20 表和规则摘要、16 份附加完整投影、完整运维历史逐笔核对。CLI 先登记 backup 后导出，导出时该次尚未完成，故只容许恢复点多出对应的一条 pending 及其原请求。源库此时应有成功的 backup 与 restore 两条。旧运维记录必须原样保留。采用完毕再启动目标，按原组接续恢复实玩。写后撤回用最新增量执行同样流程至独立 withdraw 根，核对新增的回执与资产后再重登。禁止将写前快照盖回。

### rc3 与全量离线复核

主会话从 c83bc291 构建 rc3。清单 0e00fa1bb053697217a19989ed92b91014592e67f1fd46394653a0f53b9e753e，562 项，与主线同程序同内容。重制、管理和地图等 Node 119 项通过。新空根已初始化，upgrade-m0xs2fk0 的 33 表、42 项、30 次读回、9 次重交及 9 次冲突结果与 rc2 相符，两个升级用时 5.801、5.506 秒，旧档恢复 1.641 秒。均已停库。验收线独立复核旅行草稿与 81×81 路线，12 项通过。W08 队员标记尚缺，后续包另验。

- 执行 [coverage.run](client11/coverage/README.md)，记录 coverage-my4izuhx，summary.json 摘要 78998e89dd3f4554d7f5c409c3adea9129de45255c64dbb07bb51dfdb268b340。真实 Go 逻辑使用合成数据，30 技能共 252 种职业和等级组合，120 有向配方逐一验保护、保底与继承，80 阶段 98 次交付。离线 Chrome 载入 81 图并验 106 出口、任务标记及三宠。没有普通号联网、听音或自然掉率结论。
- 画面线[边界](client11/boundaries/README.md)、桌面与入口，玩法线[仓库](client11/storage/README.md)及五段驱动，主会话复跑共 25 项通过。storage.preflight 使用内存账号，绑定套装和合成材料只允许专组 high7。复核补满包卸带与银行重登，连同前台资源回收分析辅助检查另跑 9 项通过。实测客户端权限、收费、边界、仓库和回收趋势另记。
