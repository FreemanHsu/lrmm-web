# T1060 flow/root envelope 独立有限审查

审查对象：独占树2b27c31f+e16bdf1f的Npc300GuidanceFlow，SHA cca54a92371d63f2fafb07a481d8a5c2cffd838c28482524b82dcfb8379e03b3；主库root外壳（含新增observation接线），SHA dbbba5b32e74b44c3ca5030a6a45e5a45b7f1e32ece3c17fa663b658a0deac28。按主库最新T1060合同审查。

结论：两项应在实际执行前修复的阻塞。配置观察参数/SHA接线原已知缺口已补，以下两项另有可复现离线反例。

## 1. 跨门后合法resync会被flow误判关闭代次

位置 tests/browser/npc300_guidance_flow.py:551-557。recover要求after.last_close.epoch等于before['epoch']（公共epoch）。真实standalone.py:439捕获attempt_epoch，并在467用此值记录整个GameClient连接的close；普通gate或283换图只增加公共epoch，不创建新的登录attempt。因此017→003→057→111→113后，公共epoch已+4而close仍属于起始attempt。

root外壳在resync guard生成origin_close时已经正确使用context['attempt']；flow却在调用root的stage后边界之前，用错误公共epoch先行拒绝。写前显式resync与写后resync都会受影响。probe构造public4/attempt1、3个Zone正常全部close、恢复public5，只发一次resync，仍报“Complete recovery/path/owned close/no-replay proof failed”。这并非产品/服务回归，是验证器假阴性。

最小方向：像已有HandoffFlow.recover一样，让root追加边界独立核auth_progress/origin_close及accepted latest_state；flow只核其职责的完整entry、路径、资产、业务零重放、历史收据。不要通过删除整个关闭验证放宽；应从root可信attempt证据核close，而非用public epoch自证。若需要独立组件接口，显式由root回传已验证close proof，不能从after.last_close自行猜attempt。原错例保留，修后还须反测错误attempt/旧latest_state仍被root拒绝。

## 2. 283成功转移后、flow尚未adopt时cleanup不能正常退出

位置 var/t1060_root_runner.py:273-277。close仅尝试用last_move_before接管epoch+1；未接last_npc_before。合同允许从057开始且fresh283已在16格，因此合法运行可能此前完全没有move。283 choice2成功到111之后，transfer_283在root transition边界前先运行self.check(after)；资产差异等使flow在那里停止时，root context仍在057。close看到last_move_before=None无法接管，exact(s)拒绝，零logout；在线owner需root手工收尾。

probe保留同一真实RootOwned.transition方法：同一对synthetic 057→111/B0/新66+六67+68+43/69直接调用transition能成功adopt111；仅close选择入口缺失导致“Owned public/attempt/transport context changed”。若旧last_move_before来自003，也不能拿旧图move代替当前NPC283来源。

最小方向：在close当前context.map==057且公共epoch+1时，优先使用经真正dispatch记录的last_npc_before/last_npc，通过原transition完整校验接管；不造新的转移/移动/重试。必须保留对错误NPC、旧epoch、未dispatch/回滚标记及错误目标111的拒绝。其它ordinary gate仍用last_move_before。

## 已核通过及范围

- 复用真实Flow.walk/PLAN；140段/1800秒总额，283最多12，300配置观察+最终靠近共享32。动态flags/metadata、私有规划gate遮罩、native双路径上界和原75/匹配request/generation检查保留；不改产品nav。
- fresh entry_offset来自root登录前complete_offset；初次原66/六67/68/43需唯一且与完整projection相符。后续跨门核B0/B1、66/67/68/43/69和zone chain。未预期map/epoch、活动宠、死亡、未决、资产变化均停止。
- 当前配置观察严格形状仅作为非gate导航观察目标，末态仍需真实唯一kind5 resource300且cell核同；不伪造实体、不发A6，缺失/变更即stop。root现已把部署报告纳入source集合，runtime观察source_sha与report实际SHA相等，要求部署passed/Lua一致/各console正常logout/实际tabular row，并显式传入flow。未实际读取部署内容或验证配置活态，仍属于root前件。
- 普通1/read12使用现UI；2/32预览取消零POST后才单次确认，每种used标记在dispatch前落报告；只有实际no_pass才read12/ask32，pass的22仅要求disabled，无点击。不按背包预判分支。
- receipt_proof核当前完整宿主字段、actual write floor、原A7/42窗口、唯一A7、无新43、完整金币/物品/任务终表，所有迟42仍检查。派生纯重放ordinal明确不是原RX序号。严格资产守卫只规范化已实际证明的目标任务变化，保留六宠120B/未知字段/经验金币物品/已证timer与被动vitals边界。
- hardreload请求数及游戏写计数零增长、epoch/entry/transport/receipt不变；恢复历史收据只prior_session追加且原收据不变。113→111普通门返回随后由root finally正常close；上述两处需先修。
- root沿归档auth SHA加载初选身份证明；prewrite与实际dispatch双检、fresh canonical UUID、每菜单/动作次数限定、源/lease/error门；进入route.continue_后不回滚，继承层拒绝前回滚recovery/move/NPC/closing标记。旧epoch不允许直接adopt，resync after需匹配独立accepted latest_state。未发现自动补写、重复POST或异常时新业务路径。
- main正常finally先close再保存ownership/时间，RX<=32MiB归档和source audit独立try，browser.close外finally保留。没有运行main、preflight、浏览器或外部请求。

## 离线产物

probe.py与probe-01.json记录两项原失败以及同283边界直接验证成功。selected-flow-tests.log：12项定向现有离线测试通过，覆盖choice2原包排列、迟包/假收据、严格资产、未知确认不重试、pass/no_pass分支及当前配置观察边界。未重复整套测试。

全部产物仅/private/tmp/t1060-review；未改root/task源、未触碰服务、HTTP、SSH、实服、凭据或实进程。没有生成第二套驱动；probe仅调用原方法并以mock替代外部I/O。
