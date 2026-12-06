# T120 · 普通3704拆分/合回只读SQL核验器

2026-12-07。仅新增 `tools/check_inventory_transfer_save.py`、`tests/unit/test_inventory_transfer_save.py` 和本任务单。未执行 verifier main、18800、网络、SQL、控制台、凭据读取或任何游戏动作；未修改公共 helper、数据库或已有报告，未提交。真实执行仍由 root 审核后持独占操作权另行调度。

## 固定输入与报告契约

`--baseline` 必须逐字节等于已通过的 `docs/evidence/t113-inventory-transfer-save.json`，SHA-256 `0157b313ed2ad7b5e72c22be75479cc3bb3c5c7976d54c6d373c1fc5deb9b34d`。纯函数另以规范JSON hash锁住完整报告，不能用自行修改的“passed”档案替代。基线含已核实的31条物品、8宠、金币4172224835；普通3704在口袋18×986、79空，已购普通806在17×1。固定核对 passed/read_only/console_logged_out、三次offline、metadata/schema及固定查询。

`--report` 必须 `status=passed`、`actual_game_server=true`、`synthetic_events=false`、`ended_offline=true`。沿用T113安全step结构：最后一个出现 assets/inventory/gold 或 `assets_available=true` 的step必须同时具备完整 `inventory{pocket,equipment}`、`assets{items,pets}`、gold、online/connected/ready/assets_available以及整数epoch。inventory每项严格8个数值字段；items为四元组、pets为三元组；两种物品投影必须一致。该checkpoint后必须有正常offline记录，之后的所有step都须offline/connected=false/ready=false。缺失最后字段直接拒绝，不能回退到旧完整快照。

报告对旧操作的unknown/unconfirmed不作为成功ACK，也不要求伪造confirmed。结果始终写 `transaction_ack_proven=false`：本工具只核验当前落盘与最终真实资产相符，不能把重登/SQL倒填为旧操作确认。T118 source85-only探针和之后root单独合回报告可采用同一完整checkpoint结构。

## 精确资产规则

- `--state split`：只能32条物品，原18普通3704变985，且仅新增79普通3704×1。31条原物品的serial及全部稳定SQL字段保持，只有18count按预期变化；新增79的serial与原3704完全相同，当前均为字符串`"0"`。依据T102完整记录复制，不要求正数/唯一serial。
- `--state merged`：只能31条物品，全部稳定字段与固定T113相同，18×986且79不存在。不能把32条宽泛接受为合法。
- 两种状态均完整保存、核对 `id_idx/hero_order/serial/item_idx/socket_type/socket_num/count/opt/opt_level/duration/synergy/synergy_level`。其它旧duration可随时间变化；选中18/79的3704和保护槽17的806 duration必须0。全部稳定字段同时与最后live inventory匹配。
- 8宠的完整现有SQL投影（owner、position、hench_order、monster_type、64位serial）及金币必须与基线完全一致；同时与报告的全部宠物位置/种类和金币对账。宠物HP/MP、成长等未查询字段不在SQL证明范围内。

数值必须是真正非负整数，拒绝bool、浮点、缺行、多行、未知marker、错owner、重复槽位、错身份或越界字段。serial解析保留全部uint64精度，输出为规范十进制字符串；物品serial可零及重复，宠物serial仍须8个正且唯一。报告序列及schema只保存安全数据，不保存raw console/认证数据。

## root后续运行方式（本任务未运行）

root审完源、确认T118真实报告passed并已正常offline、取得独占游戏操作权后，才可按实际私有setup文档路径调用：

```sh
python3 -B tools/check_inventory_transfer_save.py \
  --setup-doc '<现有私有setup文档>' \
  --report var/<已审T118报告>/report.json \
  --baseline docs/evidence/t113-inventory-transfer-save.json \
  --state split \
  --output var/t120-transfer-split-NEW.json
```

之后root单独完成获准合回与正常退出，使用新的真实报告、新输出路径以及 `--state merged` 再核验。工具不会拆分、合并、重登、修复、补偿或重发任何操作。不存在schema-only/任意SQL选项，参数不允许缩写，输出必须是var下不存在的新`.json`，以排他创建避免覆盖。

main先在本地完成报告、固定基线、目标状态和新输出路径检查，再加载私有凭据。只复用T098既有 `schema_query`、`schema_rows`、`validate_schema`、`STATIC_SCHEMA` 和原样 `DATA_QUERIES`（u_item LIMIT101、u_hench_1 LIMIT24、u_hero LIMIT2）。当前schema必须与T113记录逐项相同。控制台调用仅这两次固定只读查询，每次要求确认console logout；凭据只存在helper内存/既有stdin流程，未进入argv或结果。

只用既有固定 `/api/state` GET采样SQL前、资产查询前、SQL后offline，三次epoch须相同。不能把三个采样当作独占锁，因此root必须保有操作权。输出含UTC起止、工具/helper源hash起止、report/baseline输入hash起止、固定查询、schema及其hash、全量安全资产、offline、console退出与限制。文件在过程中变化则失败；不记录私有文档hash/内容。运行时异常只记录类型，不泄露console异常正文；退出码非零表示失败。

## 已执行离线验证

`python3 -B -m unittest discover -s tests/unit -p test_inventory_transfer_save.py -v`：21项通过。仅读取既有安全T113报告并在内存构造数值行；从未执行main。覆盖真实历史merged对账、32条split、状态交叉拒绝、复制零serial、64位上限与精度、旧unknown不变ACK、报告真实性/最终完整性/退出约束、bool及类型拒绝、缺行/多行/重复槽/未知marker/owner、逐稳定字段与serial保护、三个选定duration、8宠/金币保护、基线替换拒绝及惰性import无IO。另以AST解析三个相关Python文件（新脚本/测试及原helper）通过；真实SQL结果仍待root后续执行。

root已读完整257行实现与固定SQL调用边界，21纯测试自行复跑PASS。没有更改原购买核验范围；工具仅支持既定T113基线上的split32/merged31，当前仍未执行SQL。后续输出必须关联真实T118/T121新报告，不以历史T113证据代替中断保存。

## 本次实际结果及后续边界
实际split32及独立合回后merged31两次固定只读SQL通过，全部31原item稳定字段/serial、8pet查询字段/serial、gold保护；console退出。证据t120-split-save.json和t120-merged-save.json，T123独立复核通过。
