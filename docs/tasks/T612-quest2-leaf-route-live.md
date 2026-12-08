# T612：任务2的017→059→023实际通行与恢复

基线51617e0；仅三个新文件。子任务只离线实现和unit，不访问实服/API/Chrome/SSH/SQL/凭据/进程，不改gateway、网页、配置、缓存或CURRENT。root唯一实服执行。复用T609真实领取/缺叶拒绝/恢复与T610选定保存证明，不重走旧任务验证或扩大区域研究。

新fresh gateway offline204→正常login205选slot2→新01766[113,87]/68/43→017原attr101实际格（x193..204/y24..27，非矩形空洞）→059新66/68/43→059原attr101实际格（x25..26/y62..71）→023新66/68/43/UI/collision→唯一正常resync→正常下线。两个gate均核B0+1；B1可0或1，各自严格核新authenticated handoff、旧current port到另一个20167/20168、zone_connections+1和64/65 auth计数。B0无新连接不得新增auth。最多三Zone，不研究全地图归属。

初始连接attempt205与两gate后public207分离；恢复须实际close205及ordered全部Zone，不close207。新attempt208、offline209只作为预期，最终以观测结构完整校验。只有当前计划gate允许，导航全256²且当前实际collision/metadata；双native路径和真实75才是反馈，simulation仅计划和节奏。023当前197实体若可见保留完整记录和图；未见明确记录，不等待远处实体，不造spawnbox、不战斗。

所有13槽/装备/GP282476/HP44/角色成长/技能/任务日志（1=2,2=1）保持。跨新entry只允许T373宠96..99和已验证generation/context差异，完整120B用原PetView重解析，实际66/68/43后重绑定；同entry完整精确。六宠保持，无出战。仅login/select/有限move/一resync/logout，160move/900s，原30s heartbeat另限30次。无NPCopen、经济、宠物、战斗或拾取。不明结果failed且不重发；cleanup只关闭可证明本次身份和认证链，未知port/map/auth交root。

## root调用

冻结已集成HEAD及loaded gateway，重算digest，独占lease owner=root/status=active/character=1707120702/slot=2/source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch=204/offline_state_sha256/account_ref='configured test account (not emitted)'/purpose含T612/非空expected_end。lease仅声明，不是进程锁。网关必须fresh offline204/retry0/last_close=None；历史offline204/retry1/close203只用于输入证明。

```sh
python3 -B -m unittest discover -s tests/unit -p test_quest2_leaf_route_live_driver.py -v
python3 -B tests/browser/test_quest2_leaf_route_live.py --print-source-digest
python3 -B tests/browser/test_quest2_leaf_route_live.py --preflight-only \
  --source-commit "$T612_HEAD" --loaded-gateway-commit "$T612_HEAD" --source-digest "$T612_DIGEST" \
  --before-epoch 204 --gateway-pid "$T612_PID" --exclusive-root-lease \
  --root-lease var/t612-root-lease.json --root-lease-sha256 "$T612_LEASE_SHA" \
  --offline-state docs/evidence/t609-offline-final-state.json \
  --offline-state-sha256 e0f9994d846f7820958158ff540ae8901fd2554016d36882b16f9e7229aef238
```

实服仅root将preflight开关替换成`--execute-quest2-leaf-route-live --output var/t612-quest2-leaf-route-live-01`。输出须全新var/t612-*，不得覆盖失败或自动重跑。import/help/digest/preflight均离线，不读配置或凭据。

## 验证、边界与清理

离线专项聚焦双门四组合、B1/auth/attempt/public、完整跨entry资产和同entry严格、实际metadata空洞与双native、真实75、160move/禁止操作、恢复关闭全部Zone与不重放、cleanup外国身份与不明auth拒绝、固定204预检。浏览器/实服通行、023实际197和恢复仍待root执行，单测不冒充实服。自然357、任务2完成及完整1707均未验。

子任务无必要独有var。root在本功能里程碑验收、补丁等价集成和任务停用后，先归档实服报告/原包/图/必要可复现材料，再核无未提交或独有未保存成果，清任务树和临时本地分支。保留活跃、待验、未集成果、用户分支、root集成和main；不重写历史或推送。简短记录清理结果与保留原因。

9项离线专项最终2.514s全部通过，零skip；help/digest和diff whitespace检查通过。首轮恢复fixture错误将新generation固定为10（历史实际更高）导致1失败，改为前态+1后验证通过；未放宽生产新generation要求。没有执行Chrome、全默认旧验证或实服。

## actual01认证失败后的有限入口更新

root frozen e123405 的actual01仅发一次login，manager205返回0拒绝，生产自动retry206后到选角；driver按既有门禁failed，未选角色、未建Zone、未移动或经济操作，不把失败改写为通过。root精确`/api/characters/cancel {epoch:206,selection_id:3}`正常取消到offline207/retry1/close206(login,manager)，原gateway65281已停止。

后续入口只额外接受207，且须同时匹配归档failed report、root取消记录与offline207的固定SHA；完整验证唯一login、零Zone/选角/地图，以及精确取消身份和关闭链。原204路径保留，任务与资产仍由T609/T610证明，不放宽运行期自动retry；下一新fresh gateway207必须retry0/last_close=None，初始attempt208由before_epoch+1取得。其后public210、resync211、offline212仍只是预期，实际值按原守卫观测。

root使用新HEAD/digest/lease，把上述调用`--before-epoch`改为207、`--offline-state`改为`docs/evidence/t612-offline-final-state-01.json`、SHA改为`bf0767ce0bbf70c5cec88ed994dfe803d118b7dbafd14604cca11fa13a3cd6f0`，并使用新的lease与全新`var/t612-quest2-leaf-route-live-02`输出。不得覆盖actual01，不新增认证重试授权。

三原件由root归档提交；子树测试仅复制同SHA文件，不提交副本，不产生独有证据。专项补充207证明篡改/选角或Zone副作用拒绝、fresh207及attempt208、旧204保留和运行期retry仍拒绝；不执行实服。
