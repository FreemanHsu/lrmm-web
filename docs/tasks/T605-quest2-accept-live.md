# T605：任务2领取、缺叶拒绝及恢复的有限实服驱动

基线732e685；仅新增browser driver、离线unit和本记录。root独占Chrome、实服/API/SQL、网关、账号、配置、registry、共享缓存；子任务不启动或访问这些资源。复用T592已验有限基础设施与T592/T596固定证据，未重启旧验证、未导入或执行历史driver。

## 一次完整流程

fresh offline195→正常登录并明确slot2/1707120702/type0→新66确认057[173,85]和任务1=2、16物品槽/六口袋宠完整前像→057原101→003原101→017真实B0/新66/68/43→靠近当次可见NPC251[125,87]→原choice1/2菜单→101预览/取消零POST→唯一UUID领取，42任务2=1、原A7、三个实际85精确清13/14/15槽→关闭→再开原1且只使用当次32→缺357预览/取消零POST→第二个唯一UUID提交并接收原缺叶rejected，零42/85→关闭→硬刷新零POST→唯一正常resync，新66/68/43保持任务2进行中及全部13槽/其它资产，旧拒绝收据prior_session不能补ACK→正常下线。之后没有NPC open，任务2完成后的hidden switch10不在此操作范围。

057/003出口区域固定原101矩形，遍历实际collision可达格选路径；规划覆盖整张256²原图，禁止其它attr≥100。017出生不设静态框，完全采用新66；靠近NPC依据当前实体选择7..12格实际可走终点。只用原Navigation与从模拟参考点/真实reported cell两条native校验；动态怪物不造墙。Simulation只节奏/选点，原75/request_id/epoch/generation及实际SSE才确认移动。最多160次move、900秒、1login/1select/2任务action/2open/1普通choice2/2close/1resync/1logout。B1出现立即停并留root处理，不猜handoff。

## 证据、保护和异常

四份T592/T596输入均固定SHA；保留整张前后像、请求唯一ID和真实dispatch状态、全发送计数、原子drain SSE、所有新66entry/43、实际75/B0、三85及A7/42收据、静态文件SHA和截图。GP282476、六宠全部字段、其它13槽、装备、技能/SP、HP/MP/成长保持；只允许此次领取的三个精确槽删除，确认后不得重新出现。领取结果按到达顺序任意的唯一集合验证，不强制三珠前缀。缺叶必须实际原A7，不能根据库存推定拒绝。root另核原非认证包/截图，不把浏览器报告当SQL保存证明。

attempt196与两次B0后的公共epoch198分开；唯一resync预计新attempt199、normaloffline200，仍按实际close/entry核对。错误/不明不重试。cleanup只针对已证明本次login或本次写导致的生产自动恢复；后者要求精确旧attempt close、同name/type/map、单Zone、retry+1/public+1。拒绝外国retry/角色/B1/缺close，不自动补偿；已发logout不重复。经济结果不明即使安全下线，仍保留root_action_required和失败。新43只证明当前状态，不能补旧收据。

## root调用参数

先完成集成、冻结最终source commit、匹配loaded gateway、fresh offline195及独占root lease。source digest覆盖gateway/web/地图JSON/manifest、四输入和本任务三文件；主树资源变化后重新计算，不能沿用子树摘要。lease字段为owner=root/status=active/character=1707120702/slot=2/source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch=195/offline_state_sha256/account_ref='configured test account (not emitted)'/purpose含T605/非空expected_end。lease是root证明，不是进程锁。

```sh
python3 -B -m unittest discover -s tests/unit -p test_quest2_accept_live_driver.py -v
python3 -B tests/browser/test_quest2_accept_live.py --print-source-digest
python3 -B tests/browser/test_quest2_accept_live.py --preflight-only \
  --source-commit "$T605_COMMIT" --loaded-gateway-commit "$T605_COMMIT" \
  --source-digest "$T605_DIGEST" --before-epoch 195 --gateway-pid "$T605_PID" \
  --exclusive-root-lease --root-lease var/t605-root-lease.json \
  --root-lease-sha256 "$T605_LEASE_SHA" \
  --offline-state docs/evidence/t592-offline-final-state.json \
  --offline-state-sha256 64587664dddbbbf789ed0864e8908546f8642f0a9296f118fb79237a41e728a1
```

实服仅root将preflight开关替为`--execute-quest2-accept-live --output var/t605-quest2-accept-live-01`。输出必须新的var/t605-*目录。import/help/digest/preflight全部离线。失败报告不可覆盖，offline195不可盲重跑。

## 交付和里程碑清理

27项离线专项首轮3.800s全部通过，无skip；最终专项结果见下。本任务未执行Chrome/网络/实服，017真实路由、菜单、消费、恢复与SQL保存仍待root。T604后续地图不阻塞此驱动，最终source closure由root重算。无独有必要var；里程碑验收及补丁等价集成后，由root归档必要报告/原包/截图/可复现材料，核无未保存成果和停止使用，再清理本任务worktree/临时分支。保留活跃任务、用户分支、主集成和main，不推送、不改main策略。

## 离线最终核验及具体未验边界

27项专项最终通过，无skip；help/digest离线路径和diff空白检查通过。专项覆盖原始基线、全资产/精确清槽、三珠收据任意顺序/缺证拒绝、真实事件唯一归属、新66/68/43、发送前门禁、原057/003碰撞路径、整图规划/其它门禁、160步预算、两UUID顺序、禁止隐藏第三open、预览取消、刷新、旧attempt196与public198恢复、自动恢复cleanup和外国连接拒绝。基础设施只有限复制T592，不另跑历史driver或默认全套。原客户端每30秒空heartbeat有独立计数，900秒内最多30个；保留在完整packet_counts，不将其误判经济写或要求刷新时停止心跳。

尚未实证的具体分支：003→017实际是否B0（如B1即停交root）；017真实66落点与整段75路径、当次visible251/原菜单choice2→101和32的实际count；真实三85消费/42/A7及缺叶A7拒绝；真实浏览器视觉与刷新、normal resync的新66/68/43和旧收据。全部留root执行，未用合成单测声称通过。没有继续调查059/023或额外扩展harness。
