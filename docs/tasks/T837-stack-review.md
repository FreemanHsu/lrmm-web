# T837 · 普通堆叠族有限独立代码复核

2026-12-09；只读复核完成，**未发现本范围阻断缺陷**，交root继续正常页和319代表实服验收。本结论不等于实服/存档或13项逐项验收。复核后停止，不持有外部操作权。

## 范围与指纹

主库 `codex/1707-complete-client`，HEAD `4374580b1cf59bc2912c188b0cc6d57a8f773792`；审阅已集成 `3850f9d3`、`4374580b` 与root未提交的standalone能力发布、drag、帮助文案和 `test_inventory_transfer_live.py --material319` 接线。先读CONTRACTS顶部、CURRENT、T832/T833/T834/T836；向上及相关目录未发现适用AGENTS.md。

审阅文件SHA256和旧驱动AST核对结果在 `var/t837-review/review-manifest.json`，实际接线差异在 `var/t837-review/reviewed-working.diff`。这是该时点指纹；root后续改动不得沿用为新版本完整复核。本任务只写本文和 `var/t837-review`，离线单元夹具使用其既有隔离临时目录；未编辑生产/共享记录，未提交，未执行网络、Chrome、凭据、真实API/游戏/SQL、进程控制、配置或共享cache操作。

## 能力门禁与同item合并检查

- provider固定13项独立于购买/使用provider，完整八字段、严格int非bool、槽位一致、数量1..999、五附加字段0；能力返回独立clone。standalone顶层state调用同一provider，不从请求或缓存扩展集合。
- pure和session共用 `ordinary_stack`。merge显式核source.item==target.item及容量；split保留非空源；源耗尽的merge清槽。不同ID双single只走旧swap，任一多件跨ID拒绝。无原服满堆交换/截断预测。
- UI能力精确三个字段、profile/max999、13项顺序及数组完整性。缺失/畸形/嵌套能力仍仅旧3704数量入口；历史收据按已证族独立解析，不能据历史开放新动作。sync清未发选择，保留已发请求的既有所有权。
- root drag只调用transfer的 `quantityTarget`，不维护第二套扩族白名单；shift拆分/同item合并只建立预览，确认前零POST。旧整堆空槽move、双single swap保留。

## 双85、epoch与历史隔离检查

- pure仍须两个相关实际85并得到精确后像才confirmed；单证不能确认，全68后像仅unconfirmed，冲突/终态锁定；无重试/补偿路径。
- session仍走共享request lock、请求ID缓存和 `submit_economic`。写前检查epoch/client/world/zone、ready、pending所有权及完整背包前像；InventoryTransfer既有 `_gateway_write_gate_passed` 阻止排队期间85充当ACK。不要把它描述为新增了独立RX序号屏障：当前transfer未使用附魔/用药的 `_gateway_rx_floor`，本批未改该既有机制。
- 离线复跑覆盖旧epoch等锁后拒绝、排队期间双85不确认、drain期间真实模拟回执、nononline/单证重入历史不补ACK、全68不补ACK、重复ID不重发。UI继续核epoch/stream/event id，SSE终态优先于迟到HTTP，能力丢失不覆盖pending/终态。

## material319驱动有限性检查

- 新模式仅显式 `--material319 --execute --gateway-pid > 0 --output ...` 执行；self-check在导入Playwright或创建输出前返回，并拒绝同时执行参数。未带material319时仍走旧main。对HEAD旧版18个顶层函数/类做AST逐一比较，全相同；旧3704流程和所复用875/311/319附魔Flow文件未被此改动修改。
- StackFlow只覆写transfer/run，使用既有OwnedSession守卫、Flow.cancel/result/prove/recover。普通slot2精确角色、057、六口袋宠/无装备和完整fresh资产检查；必须槽18普通319×3、79空、精确能力及仅入图64/69才开始83。
- 固定18→79拆1，confirmed收据、单次83计数、同epoch原双85和完整资产核对后才79→18合1；每步正常预览取消零POST后新UUID确认。失败即止，只做正常退出，无购买/使用/移动/切图或重发/补偿。
- 更新expected后比较完整资产；仅继承既有有界自然MP增长例外，源/目标以外资产受保护。合回后expected等fresh，一次完成态resync、一次正常退出重登；恢复和重登各仅64/69，最终请求预算精确2 login/2 select/2 logout/2 transfer/1 resync。源码稳定检查和原包归档复用既有工具。
- `gateway_pid_attested` 只记录root外部声明，驱动不证明PID所加载代码或租约；T836已要求root先做唯一操作权/实际加载源核验。此次不访问进程或网关，不能替root完成这项前置。self-check只验证纯拆合双证状态，不声称执行了真实浏览器run/cleanup。

## 有限离线执行证据

全部执行一次通过，没有扩跑默认全量，也没有为十三编号复制实服流程：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_inventory_transfer_profiles test_inventory_transfer test_inventory_transfer_session test_inventory_history test_inventory_ops test_inventory_session -q
# 73 tests, 3.234s, OK；python-tests.log
node tests/js/test_inventory_transfer_ui.js
# 49 groups passed；transfer-ui.log
node tests/js/test_inventory_drag_ui.js
# 19 groups passed；drag-ui.log
python3 -B tests/browser/test_inventory_transfer_live.py --material319 --self-check
# passed；driver-self-check.log
git diff --check
# exit 0
```

实际Chrome正常页、真实319双85/恢复/重登/所选保存由root完成后另记。其它12编号未逐项实测；真实拒绝、未决切点、特殊属性/时效、原满堆交换、Windows继续属于验收欠项。本任务没有发现需要修改产品或驱动的确定性缺陷，不能据此把未运行路径标为完成。

root并行反馈的独立浏览器边界：首Chrome失败定位到离线fixture复用 `test_quickbar_offline.__quickSeed` 末尾的 `quickbarIntegration.paint`，覆盖319非快捷栏物品的draggable；正常world-player共享paint顺序为quickbar后drag。root仅在 `__stackSeed` 后恢复 `inventoryDragUI.paint` 并增加拖放前就绪等待，未修改生产绕过。收到通知时03仍运行；这是root提供的测试夹具定位，不是T837执行Chrome所得，结果由T835另记，不因本报告重标首次失败或后续运行通过。root确认生产与实服driver保持本报告指纹版本。

root已读报告及接线diff，复用前述根独立73Python/49UI/19drag结果；审查原件归档docs/evidence/t837-stack-review。T835第三次Chrome65项通过并目视319拆分截图，离线边界不变。
