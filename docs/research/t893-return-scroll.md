# T893 · 8593 回城卷轴的最小机制契约

2026-12-09；共同基线 `ac80e4d8e9534e575294dde1ff019ad5909e5cfd`。仅静态研究、离线原字节检查，无登录、API、SQL、Chrome、资产操作或配置读取。**不是功能实现或实服验收。**

可立即实施：背包选择普通8593→本地预览/取消→一次确认 `84 slot 03`→分别等待消费与回城入图。复用现有B0/B1传送，但不能复用普通药品在切图时销毁的receipt，也不能按“扣了一张”确认回城。原服务器先发B0，之后才执行扣物；传送失败仍可能扣一张。

## 固定来源与复验

精确路径、全部SHA、18个有限机器码窗口、反汇编窗口及两条原表十六进制记录在 [result.json](../evidence/t893-return-scroll-source/result.json)，生成器 [probe.py](../evidence/t893-return-scroll-source/probe.py)。原PE/ELF路径及SHA复用 `tools/research_inventory.py`；不重取原件或读取任何账号。静态四表仅由已有白名单RawExt以rb读取。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 docs/evidence/t893-return-scroll-source/probe.py
```

已实际exit0：PE/ELF及两份反汇编四SHA、四静态表SHA、item.sct SHA、8593唯一两行与固定offset、subtype12分发表、精确call及忽略返回值指令、3个合成请求。输出没有联网事实。临时ELF来源若被删除必须从已有原证恢复，不能换版本绕过hash。

|来源|SHA-256 / 记录|
|---|---|
|MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|item.sct|57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323|
|s_item.MYD|73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348，offset484179，50字段|
|s_ItemEffectiveData.MYD|8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a，offset219549，6字段|

8593原名「回城卷轴(活动)」，客户端描述「可以回到存储好的村庄。」原表type2/maxCnt999，require_level/type/value=0，equip_type=0，duration_type=0，restrict_type=2，make_synergy_type/level=0；**唯一effect=(6,12,0)**。客户端target字段8=0、type字段9=2、delay字段26=0。字段8装入PE `d2e6da`（loader425e16–425e56）；字段7/maxCnt紧邻之前，type装入`d2e6db`，不是仅凭显示名推断。

供root当前部署单行核对，沿 `check_dye_configuration.py` 的17列原顺序：

```json
[8593,2,999,0,0,0,0,0,2,0,0,8593,6,12,0,1,1]
```

这仍是静态预期，不代替root当前部署核对。历史奖励来源复用T248及F07：NPC383奖励8593×99，且设置回城点57；当前角色槽位/余量应fresh取，不能用历史槽1×99硬编码。必读中`gateway/ordinary_consumable.py`不存在，实际已读 `consumables.py` / `consumable_profiles.py` / 既有背包处理。

## 原入口、请求与前置

原背包格处理 `483f07–4841a6` 根据鼠标坐标及滚动行计算slot，拒绝空槽/待处理标记；target字段0进入`4840ed`，一般路径`484195`将3与slot传给`46ce20`。8593没有目标挑选、目的地或数量输入。快捷物品路径`476e1c–476edb`同样在target0时直接传3。原Windows究竟哪个鼠标手势触发该上层处理及逐帧界面本次未验证，不能凭此称右键/双击已实测。网页“预览/取消/确认”是明确的本地防误操作差异；取消未发意图无需服务器取消包，发出后不能撤销。

`46ce20`在`46cf48/61/72`顺次写opcode84、slot byte、target byte；只有target4才额外写u16。服务端 `HZC_Request_Use_Pocket_Item@80e0410`交叉读取同布局。普通8593目标固定本人3：

|解密正文偏移|字段|
|---|---|
|0|0x84|
|1|当前背包源槽u8，0–79|
|2|0x03，本人|

合成未发送：slot0=`840003`；slot1=`840103`；slot79=`844f03`。无item ID、count、目标map或事务ID，沿既有封包/加密。不能开放任意target，不发送非法slot/target探测（原handler可断开连接）。

服务端通用前置：当前地图 `S_ZONE_DATA +0x28` 的flag0x08禁止物品使用，`80bd5f1–80bd680`发系统消息id5并返回；空槽/数量0、无效item、等级/职业、内部状态及guild限制按通用路径可静默拒绝。8593require全0、restrict bit7未设；restrict bit4未设要求hero内部死亡标记不为1，`80bdfe6–80be015`。功能效果路径还拒绝特殊内部状态3，`80be03b/80be606`。不要给未经证明的内部字节起业务名称；网页用已有在线/存活/完整快照与共享互斥门禁。

地图flag是服务端全图规则位，不是XMP单格碰撞flags。有限检查未找到现客户端正常metadata暴露相同S_ZONE_DATA字段；不据碰撞bit8造门禁，也不为此阻塞本物品。由服务器反馈和结果核对保持权威。

## 消费、传送和失败顺序

1. `UseMyPocketItem@80bdfe6`选本人，`GetEchData(6)`取功能效果；`80be0bd`进入 `UseFuncItem`。`812de88+12*4`原word为`b46f0b08`，即subtype12→`80b6fb4`。
2. subtype12再次拒绝死亡；从hero+0x24读保存回城zone。超过255静默失败；0仍落入后续传送调用但传送自身拒绝。`80b7512–80b7559`从目标S_ZONE_DATA+0x1a取入口编号，调用 `MoveClient_ToZone(client_id,saved_zone,entry,false,0,0)`。无玩家提供坐标，不能硬编码057或随机/固定落点。
3. `MoveClient_ToZone@80d4060`要求连接内部state4、目标zone1–255、目标有效及允许等级。低于最低等级静默返回；超过最高等级发单字节CC后返回（该限制字段业务含义沿现函数静态比较，不冒实服拒绝）。**调用者`80b755e`无条件返回true，忽略MoveClient返回bool。** 因此部分传送拒绝仍走消费，不能宣称拒绝必不扣物。
4. 合法传送 `80d4155–80d41af`注销旧地图并将单字节B0入队。函数没有“目标等于当前map”早退；同图也B0并重新入图。同服路径SuccessMoveZone安排后续交接，跨服路径发GMS请求等待回复。复用现GameClient现有B0/B1；无需新增传送请求。
5. 功能效果返回后，8593无其他effect、equip_type0、duration_type0，沿`80be619→80be8cc→80be9eb→80bea9d→80be8b1→80bda78`，再到`80bdbf0 RemoveMyPocketItem(slot,1,false)`。`80a72ac–80a731b`减1/归零清槽并发85。余量大于0为`85 slot 01 record12`，用后归零为`85 slot 00`。无独立“卷轴成功”ACK，HP/MP不应套复活满值条件。
6. 源85入队在B0之后；`AddTo_ZC_SendQ@80e47c0`不按新state5拦截。但交接/断开处理另经调度，**本次没有证明85必在B1或66之前到达，更没有证明它一定能读到**。当前GameClient收到B1后关闭旧socket，不能为了等85延迟或改写该握手。消费85可能在world=None期间到来；独立receipt应在world门禁前观察并留证，不能投影旧85到新地图背包。

## 最小接线建议（供root定公共接口）

- 专门 `return_scroll` 意图，候选仅普通8593：全record字段严格整数、count1–999，option/level/duration/synergy/level全0，当前完整80槽范围。建议HTTP `{epoch,request_id,source,expected}`，expected绑定完整fresh record；线上始终固定84/slot/3。服务器可信profile开放后才显示背包按钮。
- 使用现request_lock及共享经济/移动/传送互斥，发送guard再次核身份、epoch、client/zone/world/entry、源record、存活与待处理状态；发送前保留一次操作。确认后阻止第二次使用及别的切图来源，不自动重发。原0ms delay不等于允许并发消费。
- 独立receipt至少保留source_before、source85是否观察/其记录、B0、from、目标entry及完整68后态。B0到来仅标transitioning，不能调用普通inventory.finish(unconfirmed)销毁唯一源记录；允许同一GameClient正常B0→可选B1→单次新66/完整68/69。旧socket源85需在其身份/写入后序列约束下收集，即使world=None；新世界仍只由新入图权威数据建立。
- 最强确认：同一请求隔离窗口，实际源85精确减1/清槽，合法B0与同一GameClient的新完整入图，且新68保留相同消费后态。同map可成功；新cell/目标map以66为准，不比较“map必须不同”，不要求满HP/MP。
- 若跨B1丢85，但同一GameClient的正常B0→完整新68确实精确减1，可单列“传送后态已同步，未观察消费85”，不要把68说成补到了85。是否以此接受有限后态确认由root公共契约明确；推荐保留observed来源区别。若只看到85而没有合法入图，显示已观察消费/回城未确认；如果B0入图已完成而物品未减或发生冲突，也不能整体报成功。
- 发送不明、超时、真正断线或新登录必须unconfirmed。新登录的68/位置只能恢复核对当前资产；绝不倒填旧请求confirmed。成功后刷新可复用同会话receipt但不播放/再发送。新角色不能显示旧角色receipt；计时回调只操作同一操作对象。
- 拒绝反馈分离：系统id5、CC可显示服务器消息；不要据此推定资产未变化。静默无响应是未确认，不是假造拒绝。结果不明调用现恢复流程，保留原包和完整资产，禁止自动补发/退款/回滚。

## 已交付与保留欠项

已交付原入口/目标、准确请求、静态配置、同图B0与B0先于扣物、传送失败仍可消费、旧85跨交接不保证可读及恢复契约。无生产文件改动；已有B0/药物/奖励证据复用，不重跑历史成功。

root下一步只需当前8593配置核同→专门receipt/正常背包入口→一次正常使用的真实消费与回城、完成后恢复/持久资产核对。拒绝、跨服丢85、未决切点与Windows手势/表现单列验收欠项，不把研究报告标功能完成；不得扩大至其他卷轴。第二账号与本功能无依赖。

独有var清单：`var/t893/recheck.json`，与跟踪的`result.json`逐字节相同（cmp exit0），无独有信息。可复现必要材料均已在本证据目录跟踪，里程碑清理可归档或丢弃这份重复输出。
