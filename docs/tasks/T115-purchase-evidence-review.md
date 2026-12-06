# T115 · 单件806实际购买证据有限独立审查

2026-12-07（Asia/Shanghai）。审查对象为 root 在本聊天取得明确的一件806／100游戏GP授权后生成的报告。审查基线 `fd1e30407444298dbe699a3f3d6ddbc3c619d403`。本 reviewer 仅读取既有本地文件、执行独立 JSON／SHA256 对账，并写本任务单；没有访问实时 API、网络、SQL、游戏、console 或凭据，没有运行 live 入口、改变报告／源码／脚本或提交。

## 有限结论

**PASS：现有证据支持66／111商店正常购买普通806一件、扣100GP，正常重登及随后只读存档核验一致。** 没有发现影响该结论的内部不一致。实服发送仅一次9D；最终31件物品、8宠，余额4172224835。该结论仅针对本次正常路径，不外推故障、真实成交拒绝、Windows或其它商品。

已读 `T099-shop-purchase-live.md`、`T098-shop-purchase-save.md`、`CONTRACTS.md` 购买节、`tests/browser/test_shop_purchase_live.py` 和 `tools/check_shop_purchase_save.py`。原任务单“待执行／auto-review受阻”及 CONTRACTS“实服待验”是之前状态，不能替代本次实际报告；后续公共状态更新由 root 完成。

## 购买事件与唯一发送核对

报告：`var/t099-shop-purchase-live-approved/report.json`。`status=passed`、`actual_game_server=true`、`synthetic_events=false`、`errors=[]`、`ended_offline=true`。购买请求为 `e3d1d0b4-7cd8-4bfa-a84d-807efa323c9a`，epoch6，NPC `5:2`／resource66，catalog revision1／slot0，kind2／806／base100／tax100／quantity1／total100。目录中重复806行仍保留，选择的是slot0。

| 事件ID | bridge_ms（单调时钟，非UTC） | 观察 |
| --- | --- | --- |
| 148 | 2007254403.98525 | 本请求 pending，双证均未见 |
| 149 | 2007254440.808541 | 85对应 inventory_delta，原空slot17新增普通806×1 |
| 150 | 2007254440.993791 | 同请求仍pending，仅inventory_observed=true |
| 151 | 2007254453.920375 | BE对应 gold，绝对余额4172224835 |
| 152 | 2007254454.226208 | 同请求confirmed，inventory/gold双证成立 |

上述事件epoch均6，事件ID和时间严格递增，双证位于本次pending与confirmed之间；全部17条保存事件也保持ID／时间递增。confirmed检查点有 `zone:receive:133=1`（85）及 `zone:receive:190=1`（BE）。报告保存的是脱敏事件与计数，reviewer未另读原始抓包。

11个检查点中，购买前、目录打开及本地取消均9D=0；confirmed、同ID缓存、旧epoch探针、刷新、关目录和首次正常logout均保留9D=1；正常重登和最终logout为新会话9D=0。所有非零zone send仅64、69、9B、9D及允许的heartbeat范围；无其它经济发送。首次目录9B=1，重登不打开目录。三个 `/api/shop/buy-one` HTTP分别为一次新购买、同body同ID缓存、仅epoch改5的旧epoch探针；不能将其算成三次购买。

HTTP缓存返回与原confirmed完全相等、旧epoch `serverRejected`／409由所审脚本断言并以PASS及步骤名记录；报告没有单独保存两次完整响应。这里确认其脚本与报告一致性，不冒充独立原始HTTP响应证据。旧epoch409是网关拒绝，不是游戏服务器真实成交拒绝。

## 实时快照与正常重登核对

独立逐项比较所有有资产的检查点：原30件物品槽位／种类／数量及完整inventory稳定字段均保留，仅旧物品duration按合同排除相等比较；新增slot17的806数量1，option、option_level、duration、synergy、synergy_level全部0。所有8宠的完整已保存稳定投影相同；历史T063资产与报告购买前资产一致。

每个有资产检查点地图111／坐标(176,116)不变；购买前4172224935，购买后及重登4172224835。正常重登epoch8再次取得31件／8宠，旧购买receipt保持epoch6并标记 `prior_session=true`，不是重登新成交。日志仅两个online阶段，无reconnecting／failed／transitioning；epoch7与9分别正常offline。最终epoch9 `ready=false`、`connected=false`。

## 只读SQL前后核对

before：`docs/evidence/t098-shop-purchase-before.json`；after：`var/t098-shop-purchase-after-approved.json`。两者passed／read_only／console_logged_out均true，查询前、资产查询前、查询后均offline；after均epoch9。before观察时间UTC `2026-12-06T17:49:22.485746+00:00` 至 `17:49:26.304486+00:00`；after为 `18:26:20.034454+00:00` 至 `18:26:23.933857+00:00`。

独立重算结果：原30件物品的serial及除duration外全部查询字段不变；8宠的serial／owner／位置／种类全部不变；恰增加pocket slot17一条806×1，serial字符串 `7716259040861298689`，正数且不属于原30物品serial集合，所有普通物品附加字段为0。金币恰由4172224935降为4172224835。SQL投影与正常重登的全部31物品／8宠相符。旧物品SQL有9条duration变化，live前后有6条duration变化，均保留在原报告中，没有掩盖或改写。

两次schema内容及重算SHA256一致：`0ce6bf4057e58e705297b6cffe31a2cb8b637042c2c1a57311ce670ca39ade10`。实际保存16条metadata，包含所需15项以及额外 `u_hero.serial` 元数据；工具按共用列名集合筛选会保留此项，并非额外资产查询或缺必需字段。固定资产SQL仍只有u_item 12个数值字段、u_hench_1 6个身份字段及u_hero owner／gold。

## 源码与证据指纹核对

本次核验时T099的全部56个 `source_sha256` 与磁盘一致，规范JSON重算bundle digest为 `2e75e071bf8ad6e2a904dcfb54260ed78728122a196002710a11b957e1082ccf`，与报告一致。T098 before／after各自起止指纹一致，所有引用源码、历史证据、输入报告及before文件均与磁盘一致。已向root通知完成此核对；root之后的UI文案修正不属于这次实服bundle，不能回写为本次已加载版本。

| 文件 | 审查时SHA256 |
| --- | --- |
| T099实际report.json | `efefe7695fb106c7324dfb6abd4548e4260e44da7f62ed6c99be04326ce98fd2` |
| T098 before.json | `fcf372339ef7802b2bf3a30455e786ec35443485ad74d6574ace726f477065d0` |
| T098 after-approved.json | `b5d91df80f41d5af8ec5420572ca3456a266ef7fc8b2e8efb07c0d17c3147438` |

磁盘摘要只能证明审查时文件与报告声明相符；实际加载进程匹配仍依赖root的外部核验声明。本 reviewer 未独立检查加载进程。root另报告confirmed截图仍有“已收到只读目录；仅供查看”的陈旧文案；该UI问题应独立修正，不否定上述双证与SQL后置条件，本审查没有将其称为完整视觉验收。

## 验证与范围

本地只读Python断言独立核对了11个检查点、17条事件、HTTP请求关系、发送计数、完整资产稳定投影、SQL前后字段／serial／金币和schema摘要，均通过。首次审查脚本额外假定metadata总数应恰15，实际为16；检查工具筛选逻辑后改为验证15个必需项齐全及明确额外u_hero.serial，未修改任何证据。任务单 `git diff --check` 通过。

没有覆盖partial断线、timeout／unknown恢复、真实游戏成交拒绝、Windows并排、其它商品／税率／商店、多件购买、使用或出售。9D无on-wire事务ID；隔离窗口的85／BE观察与SQL后置一致不证明数据库事务原子性，不把存档结果倒填历史未确认事件。宠物SQL不是全部成长／生命字段证明，旧duration允许自然流逝。后续任何二次经济操作必须另立范围，不能重跑固定原30→31脚本补买。
