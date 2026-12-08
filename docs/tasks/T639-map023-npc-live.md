# T639：023 NPC 原图、正常移动与恢复实测驱动

2026-12-08，基线 f6c639d，任务树 `codex/t639-map023-npc-live`。仅新增本说明、`tests/browser/test_map023_npc_live.py` 和其离线专项。作者未执行实服、API、SQL、Chrome、实际 preflight、进程或配置/共享缓存操作；实际运行由 root 独占。

驱动以 T636 actual e000d79 的报告 SHA `8bf2104a214cc7629d306e8c6bde3d4447f420253afc5387e05038f376a3cdc4` 和 rootproof SHA `912b69fa3b84aa8d497b3eeb409da7324d22579ac4226b04b170aaff3eb1c0a1` 固定前态。历史 offline252/retry1/closed251 不可冒充新网关；root 必须提供 fresh252/retry0/last_closeNone 独立状态与当前 PID lease。完整12槽、六宠原120B/功能字段、人物/技能/任务均守恒；新入图仅允许既有宠物96..99计时字节与连接局部ID变化。原 unconfirmed 历史不升级，新正常登录历史可为空。SQL serial7716523971272904706 复用既有证据，本驱动不宣称新SQL验证。

复用 T612 的017 attr101→059 attr101→023 gate/navigation/transition/audit，T615原邻域规划、唯一有完整 login/manager 关闭且实际 manager0 的额外认证重试、当前入口SSE证明及关闭机制。总900秒（870秒业务加关闭预留）、最多160个移动、一次RESYNC，失败不重跑。移动由正常 canvas pointerup→command→实际API完成，逐步绑定新75与服务器位置；镜头仅正常拖动。NPC39/223仅按当前kind5/resource/key/entry_generation确认；历史坐标仅作有界导航提示，目标是7–12格邻域，绝不走阻挡中心。每NPC最多24段邻域接近且计入总160。

原 np005 实际显示沿 T557 的正常镜头、原资源视图与截图检查；轻量观察包装只调用原 drawEntity/drawImage，记录当前epoch/key/entry_generation下可见目标矩形的实际像素变化数，不改世界、渲染时间或注入实体。截图仍须root目视检查；不冒称Windows像素/全动画等价。正常NPC选择零POST且服务按钮禁用；不调用NPC服务。硬刷新零POST保留当前NPC；恢复新66/六67/68/43与完整资产，当前实体/remoteActors精确重建、旧选择清除，再检查当前新鲜原图并正常关闭。没有某NPC则记录 `not_seen_in_current_server_snapshot`，不等待刷出；`status=passed`仅代表有界生命周期通过，只有全部三个阶段两NPC都实际绘制时 `npc_art_complete=true`。

## Root 复现

使用已冻结集成HEAD及其已加载网关commit。命令中 `HEAD40`、`DIGEST64`、`PID` 和两个独立文件摘要须由root填真实值，不把示例当attestation。

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_map023_npc_live.py --print-source-digest
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/browser/test_map023_npc_live.py \
  --execute-map023-npc-live --exclusive-root-lease \
  --source-commit HEAD40 --loaded-gateway-commit HEAD40 --source-digest DIGEST64 \
  --before-epoch 252 --gateway-pid PID \
  --offline-state var/t639-fresh252.json --offline-state-sha256 FRESH_SHA64 \
  --root-lease var/t639-root-lease.json --root-lease-sha256 LEASE_SHA64 \
  --output var/t639-map023-npc-actual01
```

可将execute替换为 `--preflight-only` 只校验冻结输入。lease须含owner=root、status=active、character=1707120702、slot=2、source_commit、loaded_gateway_commit、gateway_pid、before_offline_epoch=252、offline_state_sha256、account_ref=`configured test account (not emitted)`、上述baseline_report_sha256与baseline_proof_sha256、purpose含T639、非空expected_end。source digest包含生产gateway/web、复用驱动、三新增文件和固定证据；每次POST重验源及当前HTTP静态字节。输出必须全新var/t639-*目录，保存完整report、请求/事件/身份关闭链、完整状态、图像draw贡献、当前atlas摘要与截图。root另行归档原始非认证包和外部PID/独占证据。

## 离线验证与交付边界

实际离线命令：`PYTHONDONTWRITEBYTECODE=1 LRMM_CONFIG=/dev/null/t639 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_map023_npc_live_driver.py -v`；9项全部通过，0.280秒。`git diff --check`通过。没有默认全套或浏览器/网络执行。

仅少量专项：固定T636前态/独立fresh状态、资产漂移与历史receipt、当前NPC身份/缺失/歧义、160move/一次恢复/禁业务预算、NPC阻挡中心邻域、跨图关闭attempt、公用认证/transition复用及实际draw贡献观察器。尚未实服验证正常点击命中、真实新75、两NPC出现/画面、刷新/恢复和最终关闭；不可把本实现或离线测试当实际成功。root实际运行后据报告更新结果，不改写失败报告或重复既有任务2/经济验证。

本任务无独有var必要产物；里程碑验收集成后按持久协作规则核无人使用、补丁等价、无独有未保存成果，再归档证据和清理任务工作树/临时本地分支。保留main/主集成及用户分支，不推送或重写历史。

## root实际01

4ec1d05→bd1bf97，9专项0.275s通过。冻结bd1bf97实际253017→254059→255023、27真实75，正常/刷新/恢复三个阶段39与223均原图绘制并确认名字，当前选择未开放业务按钮；256恢复与正常offline257通过。root300非认证原包、独立27网关wire_update与SSE/计数、226源/全资产/十截图核验，恢复两图目视，见evidence/t639-root-verification-01.json。root原假设transition raw含75不成立，已改核真实独立网关日志，无伪造包/无原报告修改。最终02317369、HP56/GP1719915、12槽/六宠/任务保持。网关543已停、wrapper21743 exit143、driver71945 exit0，隧道关闭、lease released。任务树/分支/附件已验清，完整bundle保留。后续主库仅修静止通行更新提示文字，相关碰撞JS通过，旧实服冻结源不改。
