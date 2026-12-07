# T354 单张普通8115卷轴复活实服工具准备

状态：**仅准备，未执行实服，待root主验收**。只修改三个新文件：
`tests/browser/test_pet_revive_scroll_live.py`、`tests/unit/test_pet_revive_scroll_live_harness.py`和本文。
没有访问18800、凭据、SQL、console或网关进程，没有消费卷轴。D09整体仍未完成。

基线为b93f9b8加主库T348–351及root公共接线；执行前必须由root提交、冻结实际工具和加载代码。
授权参数只是工具闸，不能替代用户真实消费授权或root独占实服操作权。

## 固定边界与完整前像

- 角色1707120701、type0、正常选角slot1、地图057、gold0、一个Zone连接、retry0。
- 唯一物品槽2普通8115×10，完整八字段与五附加字段0；唯一目标口袋槽1、resource208、level16、variant1。
- 六宠当前槽位为1/2/3=208lv16、4=327lv38、5=278lv35、19=341lv38，equipment_slots0。
  每只宠物以真实120B origin重新解析，再与完整public行逐字段比较；不把hash/generation当永久身份。
- 全12背包行、equipment空、六宠、角色、技能、任务和完整屏障保留；原奖励receipt和永久journal operation不变。

开发时root发现初稿把槽3/19的种类写反；已按最新T345脱敏证据纠正，并加入直接读取
`docs/evidence/t345-revive-quotes-live-01/report.json`的before_public回归。
报告SHA256为`85abec118c7f112f9f26ec895486d8d9456ecfbdf4ca3a7477d47f245a5a1062`；
实际槽3=208/16/HP136，槽19=341/38/HP689。工具执行仍取当前完整前像，历史报告不替代当前服务器状态。

## 正常UI与唯一预算

复用既有T266/T292的独占lease、源树/实际HTTP资源hash、root另行证明loaded gateway、
正常Chrome登录/选角、原奖励保护和自有连接清理规则。此次不寻找NPC、不走路。

正常流程为登录→slot1进入→点击正常`pets-panel`入口→选择物品2和宠物1→显示10→9预览→
取消并核零POST→重新选择同一对→点击“确认消耗1张复活”→权威确认→一次普通网页reload→正常退出。
`page.evaluate`只读取现有公开UI字段；没有JS直接post、合成SSE、替代状态、dispatchEvent或route.fulfill。
截图只限自己的卷轴面板。

HTTP变更白名单严格只有login、characters/select、一次`/api/pets/revive/scroll`和logout；
仅失败时允许当前自有lobby的characters/cancel，与logout共用一次close预算。
scroll必须严格七字段，epoch/完整item/完整source/gold与当前前像相符，且已完成取消零POST证明。
预算在转发前消耗，未知投递也不能重发。禁止9F、第二C3、召唤、收回、宠物移动、角色移动、
奖励、库存操作、resync、故障注入、重登、SQL与进程控制。

## 确认、恢复与证据限度

成功要求唯一C3发送计数、实际A4与85接收计数各增加1、同request_id的完整confirmed收据，
并严格比较全量after-state：只有槽2数量10→9与槽1的真实A4派生投影变化，variant1→0且HP/MP均为max。
其他完整资产和gold完全不变。A4派生前像由真实origin计算，仅作只读比较，不写网关或浏览器。
公开包计数不能独立证明顺序；顺序证据依赖已冻结T349/T351只允许A4后85的权威观察器。
工具不声称保存成功、跨重登持久化、原始网络捕获或Windows对照。

partial只容许原状态、A4单半状态或完整预期状态；85先减量、任何其他差异、conflict/unconfirmed、
超时、浏览器错误均失败，不重试。即使gateway已将ready降为false，仍保留同epoch/同角色的
限定公开资产、operation及包计数，随后关闭捕获的自有连接。旧epoch/retry或角色更换不接管，
若无法证明当前关闭归属则报告`root_action_required`，绝不关闭替代连接。

确认后最多一次网页reload，只重开读取/SSE，要求完整资产及收据一致、C3/A4/85计数不再增加。
无关的服务器被动包可以增加；它们不被错误要求冻结。正常结束检查完整close(login+manager+zone)、
原reward journal operation不变及所有执行源/实际静态响应hash稳定。

## 离线验证

```sh
python3 -m unittest discover -s tests/unit -p test_pet_revive_scroll_live_harness.py -v
```

15项通过（0.106秒）：请求路径/地址/阶段/严格前像拒绝、实际T345完整前像、A4/85与收据必要性、
资产差异、唯一预算、正常UI mock全流程、reload零C3、未知恢复保留观测、同owner清理、
替代连接不接管、错误脱敏、源树/静态响应冻结、授权/导入/help惯性。socket、subprocess、
urllib真实网络、runtime读取和真实browser均由测试明确禁止；mock流程不是实服证据。

T357独审P2修复：原流程在C3已处理但UI `click/expect_response`抛错时直接进入cleanup，
没有保存cleanup首次GET的最终状态，退出后可能只留下发送前count10/operationNone。
现提取`capture_owned_observation`供inspect和cleanup共用，在cleanup第一次读状态之后、任何关闭之前
立即保存同epoch/retry0/固定角色/地图的限定公开资产、operation及计数，不要求ready或成功audit。
工具仍报告failed，不能因最终看到confirmed就把UI失败升级为正常验收通过。
新epoch/retry/角色/地图不记录也不接管，唯一消费和close预算不变。

修复后同命令17项通过（0.146秒）。新增真实控制时序的离线回归：先由guard放行C3，服务器mock
置为完整confirmed/count9或A4-only/readyfalse，然后normal直接抛异常，中间不调用inspect；
execute仍失败但退出前留存实际最终状态，且只发一次logout、不重发C3。
另检五类替代owner不会覆盖已有观测或发关闭。此修复仍仅离线，待T357复核及root主验收。

## root独占运行方式（本任务未运行）

先完成用户消费授权、提交工具/生产接线、实际部署并独立核对自有进程loaded来源与当前关闭状态。
以下占位值必须换成当次真实完整值，不能照用旧epoch或旧加载提交。`--print-source-digest`仅离线读取源：

```sh
.venv/bin/python tests/browser/test_pet_revive_scroll_live.py --print-source-digest
```

已有完整关闭证据的示例：

```sh
.venv/bin/python tests/browser/test_pet_revive_scroll_live.py \
  --exclusive-root-lease \
  --authorize-one-scroll-consumption \
  --source-commit <工具完整40位提交> \
  --source-digest <上一步64位摘要> \
  --loaded-gateway-commit <已独立核验加载的完整40位提交> \
  --expected-offline-epoch <当前offline_epoch> \
  --expected-close-epoch <实际last_close.epoch> \
  --expected-zone-connections <实际关闭角色中zone数量> \
  --output var/t354-pet-revive-scroll-live-01
```

如果是root另行完成的fresh启动且确实无连接历史，用`--fresh-start --expected-zone-connections 0`
替代close-epoch/旧zone参数；仍须实际fresh空状态和奖励永久watermark证明。工具自身不会启动或重启网关。
输出目录必须全新且为`var/t354-pet-revive-scroll-*`，禁止覆盖已有结果。失败保留原报告，不以第二次执行替代失败。

尚待真实验证：服务器对该普通8115的接受与消耗、实际A4/85/收据、真实Chrome交互和reload、正常退出。
持久化、重登、故障切点、后续召唤/收回均不在本工具内。
