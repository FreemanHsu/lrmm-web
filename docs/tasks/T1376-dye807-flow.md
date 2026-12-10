# T1376 · 既有染色driver的封闭807模式

基线 `3e056a43a98c247c29b73c92cd39d7c9bb648ae9`；只改既有 `tests/browser/test_dye_item_live.py`、新增有限unit与本task。旧 `assets/choose/proofs/run/main` 源码逐函数与基线完全相同，默认806入口/CLI/既有自动relogin没有改变；新增模式不从CLI启动。

`run807(x, raw)` 只接root已经认证并选择的slot2。必须有同步 `x.dye807_boundary(stage,before,after)`，五stage为fresh/transfer_before/transferred/resync_before/recovered。根先核真实认证/原B0/latest完整绑定并认领后，flow才检查新entry资产；缺hook在初始化前拒绝。`raw`是root受控捕获，`x.report.raw_offset`必须包含fresh初始66/67/68；复用packet_rows的8MiB/完整行边界。EXTRA807列源码依赖，根另外持有全部原执行环境冻结。

唯一流程：fresh057/type0/1707120702/8569/appearance0/空装备/六口袋→现有OwnedSession.approach（历史点只是搜索提示，交互必须当前唯一283/66和16格reported_near、无pending完整原motion）→正常283 open/原A7 option2→一次真实111转图→当前9C mode0/tax100的普通807数量1，动态wire槽/报价≤500→预览取消0POST→唯一9D/85+BE confirmed→关闭shop→正常背包807预览取消0POST→唯一84/实际FC23017+源85 confirmed→精确新色avatar已加载→硬刷新0POST→一次completed resync→返回final供root正常关闭。源槽只取此次已确认购买receipt，不用历史首空。

Dye807Assets/purchase_proof/dye_proof是T1375唯一资产守卫接口；完整proof分别显式赋guard.purchase/guard.dye后再observe，每次observe重证。flow不会归一未经证明的变化，也不会拿恢复包补旧ACK。根与flow前像可能有不同bridge_ms，应分别用各自实际前像重建，不要求整份前像字节相同。

根观察标签：dye807_fresh、dye807_before_buy/dye807_purchased、dye807_before_use/dye807_dyed、dye807_before_reload/dye807_reloaded、dye807_transferred_before_validation、dye807_recovered_before_validation、dye807_final。两个before_validation只先记录；对应hook先完成可信认领。report.dye807_purchase/dye807_dye保留完整before/after/body/receipt/raw。预览取消、刷新分别有零POST标志。

全程600秒/24move，单次接近≤12；不随entry重置预算。未决/拒绝/冲突/换entry即停止，无经济重试、自动补买、第二resync、额外relogin或自动close；已开始标志锁存，包括失败尝试。root仍负责独占租约、前写guard、自动恢复cleanup-only、实际原包与正常退出。

有限检查覆盖精确资格、动态重复catalog行与真整数、费用/能力拒绝、部分/旧代收据停止、时间/动作预算、缺hook零初始化、失败无后续、正常阶段顺序、旧806逐函数字节保持以及新模式无browser/auth/close调用。控制顺序替身仅验证控制流，不称真实资产通过、正常页面或实服成功；真实资产模块由独立T1375交付并由root组合。日志与依赖指纹留var/t1376，不提交其副本。

原T1368/T1371实际边界保留：807不同色尚无本轮实样；8326未知duration严格不变；不会用本模式解决活动宠HP/MP债、Windows全帧或SQL保存。无网络/浏览器/SQL/服务/凭据/共享缓存调用；不创建新登录驱动。

最终有限检查：unit-01/02各12项通过；root精确头像加载要求与取消/刷新反例补充后unit-03共14项通过，git diff --check通过。前三轮均无失败，不伪造失败日志。首次及恢复截图前均验证liveAvatar.current为目标catalog对象、hair-layer4-v2、image.complete===true及naturalWidth>0；不称全帧Windows。EXTRA807已按T1375作者固定清单覆盖其helper.EXTRA（含测试/task/学习原件），该分支不复制或提交其实现。T1375尚独立收束，未运行本模式完整资产组合；root顺序集成后进行实际helper组合验收。

T1379组合修正：原C=T额外假设由历史真实753原75否证（164,105→159,108，NPC283正常交互），原源码/失败probe冻结在主库var/t1379。新idle只核无pending、position_valid及非resync；接近仍必须完整reported_near16格。复用原navigation pacing作最多既有12秒剩余时间+250ms等待，随后重新全资产/当前NPC路径检查；不把估计当到达ACK，不写cell/target/deadline，不加请求/恢复/重登。新增两个窄motion控制回归，slot0历史只用于隔离motion条件，不声称接受其807资产资格。

追加修正验证：unit-04共16项通过，git diff --check通过。原unit-01/02/03及原SHA256.json不覆盖；新源码和unit-04指纹另留SHA256-motion.json。T1379另在主库独占目录组合了T1375冻结真模型的2个现有测试，未引入新ACK或运行driver；不替代实际完整页面/网络验收。
