# T557 · 实际地图服务 NPC 外观验收驱动

分派基线1148754；独立树`/Users/jun/.codex/worktrees/t557/lrmm-web`、分支`codex/t557-service-npc-live`。本任务只新增浏览器驱动、离线测试及本文，子agent不操作Chrome、网络、游戏、API、SQL、配置/registry、root缓存或进程。真正执行与画面验收由root独占。

## 有限验收入口

`tests/browser/test_service_npc_live.py`：正常UI登录、选slot2/1707120702，等待完整实际66/六67/68及NPC84[72,82]、90[100,104]；只用正常鼠标拖拽相机取景。核对正常GameplayUI的`npc:84→np004`、`npc:90→np044`、图集已加载、实际drawOrder/屏幕位置；自然观察5.2秒，记录当前动画texture及画布区域像素摘要变化并截图。正常同会话reload后再次取景验证零POST，正常UIlogout结束。

请求护栏仅放行三种各一次POST：login/select/logout。其它动作包括移动、菜单、经济、fault/resync全部阻断。只允许同源正常静态文件及config/state/events GET；没有认证数据输出、假实体、时钟推进、绘制wrapper或强制render。画布区域变化与正常绘制来源是浏览器证据，root仍须查看截图；不宣称原Windows像素或墙钟等价。T552移动/购买UI、T553经济恢复及T554保存证据复用，不重跑。

T553实际report与offline156/retry1/normalclose155固定SHA，只取唯一before_normal_close完整公开资产作基线；不递归import旧驱动或绑定历史链。钱包4100、13槽含3704槽12×3、六宠、无装备及成长/技能/任务完整比较。freshgateway156要求retry0/zerozone/无旧close；初次新66允许entity ID/保存位置变化并记录实际cell，之后连位置一起冻结；不读旧75猜入图坐标。来源与loaded gateway/PID/rootlease用root显式参数绑定当前HEAD，源哈希和实际静态文件哈希保持。源码摘要不要求本树存在生成缓存/账号配置。

每次POST在发出前预留预算，错误/超时无重试。失败后仅清理已发起login所拥有的连接；页面/保存/来源错误不得阻挡一次logout，已预留logout不重发，无法证明关闭则报告root_action_required。鼠标位移必须超过真实6px阈值并核实际相机变化，未建立拖拽不释放成点击；意外POST仍由请求护栏阻断。

## root调用

先正常重建缓存、集成代码并冻结HEAD，root独占启动freshgateway且持有active T557 lease；工具不启动网关/转发、不管理进程。沿用已有lease字段：owner/status/character/slot/source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch/offline_state_sha256/account_ref/purpose/expected_end。source与loaded值为实际当前40位HEAD；beforeepoch显式传156（已关闭后续同资产只读轮次可显式传当前epoch及对应offline证据）。

```sh
python -B tests/browser/test_service_npc_live.py --help
python -B tests/browser/test_service_npc_live.py --print-source-digest
```

离线`--preflight-only`及真实`--execute-service-npc-view`均需：`--source-commit`、`--source-digest`、`--loaded-gateway-commit`、`--gateway-pid`、`--before-epoch`、`--offline-state`、`--offline-state-sha256`、`--root-lease`、`--root-lease-sha256`、`--exclusive-root-lease`。真实执行额外`--output var/<新目录>`，只使用本机18800/已安装Google Chrome，最长常规验收240秒；不自动重复失败登录。报告含来源、lease、公开状态、请求/响应、静态哈希、截图、自然动画样本、清理结果。

## 离线验证及交接

实际离线结果：8项通过（0.140s）；help/digest成功；VIEW/PIXELS两段只读JS通过Node语法检查。本树没有本地生成缓存，未将其缺失判为回归。

测试命令：`/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_service_npc_live_driver.py -v`。覆盖实际历史/新入图边界、完整资产保护、三POST/异常清理、误点击请求阻断、缩放拖拽/失败不释放、离线惰性preflight。不连接Chrome或gateway；真实请求、画布显示及原Windows差异均由root后续验证。

本子树无必需生成资产。完成提交后停工，root按里程碑核集成等价后清理；实服报告/截图会由root写入主树指定新var目录，应归档后再清理其执行材料。

## root 真实验收

88bd08d集成为8ba11f2，root8离线测试0.166s通过。实际source ef95fa4，driver10643 exit0：157真实入图057/[86,90]，正常拖动相机两NPC及同会话刷新，各57自然样本，84/90观察到4/8原帧。仅三个正常POST、零移动/经济动作，完整public资产保持，normalclose157/offline158/retry0。root核157来源/143Git/78静态源、12截图hash并目视四主图，19非认证原包中66/两NPC6A与状态/UI一致；报告及截图归档evidence/t557-service-npc-live-01，主核t557-root-verification.json，terminal t557-offline-final-state.json。已下线自有PID25930 SIGTERM释放，wrapper35349 exit143及五端口free，lease released；未做新SQL或Windows比对。
