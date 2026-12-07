# T499 正常Chrome仓库数量闭环

独立工作树 `t499/lrmm-web`，分支 `codex/t499-storage-stack-browser`，基线 `6223ed83fd7dd2b2f744f360eba03d2986d146dd`。仅新增本记录、`tools/check_storage_stack_live.py`、`tests/unit/test_storage_stack_live_driver.py`。root独占实服/API/SQL/凭据/进程/共享缓存，本任务全部离线；生产、旧driver与已有证据未修改。

## 一个玩家功能闭环

复用T471/T474正常登录、地图导航命中检查、HTTP/SSE采集、全资产快照与正常退出框架，精确核当前NPC84/057和NPC89/111 capability（5904/8115，8115上限999）。明确选择slot2；记录当次完整三角色行并在选角前逐字冻结，T482最终完整public作跨登录持久资产参照。当前地图位置从新66读，不固定历史75,92；至少一次普通canvas移动，以新75的generation、target、received_ms、计数增量及near16碰撞路径证明真实可交互，不合成位置。

唯一新08必须60/60、物品宠物全空、stored_gold4200000000。背包2是普通8115×10、3是5904×1、12背包/六口袋宠/无装备出战、GP9000/lv6等均核；类型1口袋8326时效10800严格不变，不搬用主角复杂时效豁免。依次由普通数量输入及确认按钮发送：

1. deposit2：bag2 10→8，store0 0→2。
2. deposit3：bag2 8→5，store0 2→5，合堆。
3. withdraw1：bag2 5→6，store0 5→4，部分取回合堆。
4. withdraw4：bag2 6→10，store0 4→空，全部取回合堆。

四次唯一新request_id，前一次双域confirmed及精确所有槽位后态才允许下一次。请求仍仅epoch/request_id/session_id/generation/revision/direction/source_slot/quantity/expected_source；目标槽不发给服务器。每次要求实际F7一次及85/F8接收增量、同epoch/session/generation收据双证、库金/库宠/目录容量和全部非目标资产不变。当前会话完整public仅允许移动cell和自然本人MP变化，其余字段（包含宠物原始记录/来源）严格；跨会话使用已验持久投影。最终还原原资产，不能靠等总量容忍换槽。

只在首次预览做0/11/1.5/空值非法输入和取消，检查禁确认、错误反馈、零POST/零游戏包和资产不变；其余取消/拒绝复用已有离线证据，不增加经济动作。正常硬刷新由产品启动GET config/state/events恢复，零POST/零business、同连接同epoch/transport、同收据/目录，检查可见背包和仓库结果。然后正常局部关闭与退出下线。任何拒绝、未知、单证、异常或源码漂移停止；只尝试一次当前自有连接正常清理，绝不重发或为回到原数量补操作。

## root运行与冻结

不启动网关。root在集成提交后重新取得完整HEAD/source digest，核独占lease、实际当前offline和自有正常网关loaded source。`--loaded-gateway-commit`检查全部gateway源与该提交相等，但PID/cwd/loaded来源仍为root独立运行身份核验；HTTP assets记录证明实际served bytes，不能替代loaded进程证明。hashes覆盖三新增文件、所有实际导入的本地helper、全部gateway/网页源及T482/T494固定证据；缺缓存不在子树构建共享产物。

当前root准备情况只是执行前背景：新normal gateway为fresh进程，offline121/retry0/last_close=null/zone_connections0。执行前必须重新实读；以下参数仅适用于实读仍匹配的同一新进程：

```sh
T499_SOURCE_COMMIT=$(git rev-parse HEAD)
T499_SOURCE_DIGEST=$(python3 -B tools/check_storage_stack_live.py --print-source-digest)
python3 -B tools/check_storage_stack_live.py --execute --exclusive-root-lease \
  --source-commit "$T499_SOURCE_COMMIT" --source-digest "$T499_SOURCE_DIGEST" \
  --loaded-gateway-commit "$T499_LOADED_COMMIT" --gateway-owner-pid "$T499_GATEWAY_PID" \
  --gateway-owner-cwd /Users/jun/Repos/lrmm-web --fresh-start \
  --expected-offline-epoch 121 --expected-zone-connections 0 --output var/t499-quantity-01
```

输出目录必须不存在，保留失败证据；不能重用本目录重跑四次经济操作。执行参数不提供任意角色/物品/数量/接口。正常刷新恢复不等于经济中断恢复、持久保存或崩溃原子性；本交付没有任何新实服成功声明。

## 离线验收与交接

专项覆盖四次数量/合并/清库，双域及旧收据/计数/目标槽拒绝，非目标背包/宠物origin与generation/时效/金币/任务/库金保护，新能力白名单，真实75时间戳，取消前禁止发送，未知永久停止及一次正常清理，fresh输出/源冻结，离线入口依赖hash，最终四动作/刷新/下线验收约束。已执行17项专项全部通过（0.254秒）；真实 `--help`、`--print-source-digest` 离线入口及 `git diff --check` 通过。未重跑完整默认回归，root已在主树完成；不为本子任务重复已可靠验证。

全部必要成果在三个跟踪文件，无仅存于子树var或/tmp的独有交付材料。提交后停写供root验收集成；里程碑清理前核完整补丁等价或实际集成记录、无活跃使用及未保存独有成果，保留main、主集成、活跃/待验收/用户分支。阶段报告不作审批节点。
