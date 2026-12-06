# T099 · 正常单件806购买实服验收脚本（仅准备，未执行）

root独占实服操作权。任务基线 `dc79bc597e51bf91dce0e07a966bac900b4b9d91` + T093–T095公共整合；T096 reviewer follow-up仅拥有 `tests/browser/test_shop_purchase_live.py` 与本任务单。此次不访问网关/API/游戏/console/SQL，不运行live入口，不修改实现/公共代码/缓存、不提交。T094正在另行修复UI；执行前由root审查并确认实际加载版本。

## 交付与限制

脚本仅准备完成，**没有执行9D或取得真实成交证据**。已阅读CURRENT、CONTRACTS、T095、T090只读目录脚本与T063/T074惰性selfheal helper；不导入历史具有顶层执行行为的NPC脚本。仅复用 `assets`、`state`、`force_own_logout`，这些模块导入无I/O。脚本自身 `__main__` 保护，无导入时联网或输出写入。

实服执行是root后续动作；先解决T096发现、完成当前UI整合/复核、取得独占游戏租约，并核对HTTP93333加载代码。磁盘SHA不是实际加载版本证据，参数 `--loaded-source-digest` 是root对此的明确外部核验声明，脚本不假装自行证明进程源码。

只覆盖正常购买一件806，绝不运行partial/fault、移动、攻击、技能、拾取、物品使用/出售/转移、宠物/装备操作或SQL。保护固定基线为111/(176,116)、商人66/(175,120)、4172224935金币、原8宠30物品。角色不在该位置或任何资产不符就停止，不寻路、不放宽基线、不主动修复。

## 计划执行顺序与硬门禁

1. 要求全新 `var/` 子目录、显式 `--execute-one-purchase`、源文件摘要与root加载版本声明匹配；起始网关必须offline/未连接/未ready、具备精确66/111的 `buy_one` 能力。
2. Chrome正常登录。历史固定基线逐项对照T063与T090全部8宠/30物品的槽位、种类和数量；当次捕获完整inventory记录与全部宠物已解码稳定字段，再对照后续状态。要求完整pet/skill快照、存活、无运动/战斗/其他资产pending，位置证明为静止(176,116)，唯一商人66在(175,120)。不继承旧目录。
3. 正常UI选择商人、只打开一次目录。要求唯一9B、mode0/resource66/tax100、实际UI与权威目录一致、wire slot连续；动态选择第一条kind2/resource806/base100，保留重复行，不硬写目录slot或新背包slot。
4. UI选择→截图→取消，本地取消后断言购买HTTP为0且9D为0。重新选择相同行，再核源码未变化/无浏览器错误，只点击一次“确认购买一件”。路由guard只在这个阶段允许一个全新购买请求；严格body字段、所有整数类型、expected固定806/1/100、NPC/目录revision/实际slot绑定。
5. 等待**当前request_id**的非prior_session confirmed；原空槽必须新增普通806×1，全部option/duration/synergy为0，原库存稳定字段不变（旧duration可自然流逝），原宠稳定字段不变，金币恰减100；85新增槽及BE绝对余额必须在真实日志的本次pending/confirmed事件窗口内。仅HTTP成功、UI文字、单证、重登快照都不充当成交双证。
6. 严格同ID、同body HTTP缓存核验；只允许一次，必须返回完全相同confirmed结果、9D仍1。再仅一次旧epoch请求（原body的epoch-1），要求serverRejected及HTTP409、9D仍1。
7. 刷新SSE/GET状态不登录、不重买；目录关闭不发游戏取消；正常logout→普通重新login。新会话再次核对原完整inventory与恰新增一件806、金币-100、原宠稳定字段，要求9D=0/9B=0。最终正常logout并确认offline。
8. 核对日志只有两个正常online阶段，无reconnecting/failed/transitioning，无中间换epoch；购买会话所有检查点9D最大1、重登会话0。所有zone send只能为heartbeat/64/69/9B/9D；普通移动72及所有其它经济opcode均失败。HTTP总共三次buy-one是一次新意图、一次缓存、一次旧epoch拒绝，并非三次购买。

任何异常没有经济重试。保存白名单失败前快照后，只调用自有网关logout释放本任务会话（GET config仅内部取token，POST logout空body，GET state确认）；不输出token、headers、配置/认证包。任务开始前就检测到已有连接时，不接管/关闭它。异常无法下线则report失败并明确 `ended_offline=false`。

## 证据与诚实边界

仅新建输出目录，写 `report.json`、`01-local-confirmation.png`、`02-confirmed.png`、`03-relogin.png`。报告保存脱敏白名单请求体/阶段、源文件SHA256/基线提交、确认事件、完整库存与宠物稳定投影、会话packet_counts、normal relogin和最终offline；不保存浏览器headers、config、认证票据或原始网络抓包。

T063/T090历史证据有完整资产列表，但只到storage/slot/resource与item/slot/count，不包含全部历史record字段或SQL serial。因此脚本另取本次发送前完整inventory为保护基线，除原已占槽duration自然流逝外全部字段严格比较，所有实际duration值仍写入证据；新806含duration在内必须严格全零。宠物比较已解码稳定字段及非HP/MP stats，HP/MP可自然恢复，opaque record尾和raw_hash不当永久身份。正常重登只证明当前服务器重新给出相同新资产与余额，**不替代root后续SQL存档serial/原资产对账**。

源摘要包括gateway/*.py、web/*.js、index、脚本及两个惰性helper、T063/T090历史JSON；购买前与结束均复核稳定。协议9D没有on-wire事务ID；本次隔离窗口双证是观察确认，不证明数据库提交原子性。没有Windows并排、partial断线、真实拒绝成交分支、其它商店/商品/税率测试。

## 离线验证（已执行）

- `ast.parse` + builtin `compile`：PASS，`-B`不生成bytecode。
- `.venv/bin/python -B tests/browser/test_shop_purchase_live.py --help`：PASS，未创建输出、未联网。
- `--print-source-digest`：PASS，只读磁盘并输出摘要，不创建输出/联网；摘要会随root当前UI修复变化，不固定复用旧值。
- 在mock `urllib.request.urlopen` 全程抛错的环境下 `runpy.run_path(..., run_name='t099_offline_import')`：PASS，证明helper与脚本导入惰性。
- 同一禁网进程中纯 `validate_post` 验证：正常固定body通过；bool/float数字别名、额外字段、NPC64、非法ID、move/fault/use-hp/selfheal/resync/sell路径拒绝；login/logout仅空对象通过。
- `git diff --check`：PASS。没有运行live main入口、启动Chrome、连接18800/实服、SQL或写var证据。

root主审通过且完成加载版本核验后，先离线运行 `--print-source-digest` 取得当前值；实际命令模板如下，**本任务未执行**：

```sh
.venv/bin/python -B tests/browser/test_shop_purchase_live.py \
  --execute-one-purchase \
  --loaded-source-digest '<root核验后当前摘要>' \
  --output var/t099-shop-purchase-live
```

若该输出路径已有内容，脚本拒绝覆盖。任何已经新增806或扣款的失败运行会使固定原基线不再满足，不能通过重跑脚本补买；先由root检查真实状态并另行决定后续范围。

主审补充：root指出旧物品duration自然流逝不可误报成交失败；已加入 `stable_inventory()`，仅原已占槽比较时排除duration，完整原始record仍保存，新增806 duration仍严格0。该修改仅验收脚本，无app代码变化。root告知其当前加载976ccc5/HTTP96304/offline epoch0；本agent未访问或验证该运行状态，执行前仍由root核对摘要。

## root启动受阻
代码976ccc5已加载自有HTTP96304，脚本c8c645f与digest a8be42b702684c9eaab042d481c524e66cda214c67b4d530d8c3b048920906a9已主审；T098购买前SQL通过。真实执行命令在CreateProcess前被auto-review拒绝，未运行脚本、未登录、未发送9D或扣款。理由：游戏金币购买/背包写入为不可完全回滚经济变更，review把用户“购买付费内容先确认”视为本次需具体批准。已问用户是否允许一件806/100游戏GP，无现实支付/不使用，等待答复；不得改用间接路径规避。

用户已明确许可1件/100GP后，root以fd1e304新网关HTTP2490执行：PASS，仅一条9D，真实85新空槽17/806×1及BE金币4172224935→4172224835双证；取消零购买，同ID/旧epoch不重发，同epoch刷新及正常重登无重复。原8宠/30物品保持，新总31items。最终offline epoch9。源码bundle2e75e071bf8ad6e2a904dcfb54260ed78728122a196002710a11b957e1082ccf稳定。T098after固定只读SQL已PASS，原serial/属性保持、新806正serial唯一、扣100GP，console退出。证据t099-shop-purchase-live.json和t098-shop-purchase-after.json；无真实拒绝/partial/第二笔。T115独立复核进行。截图里陈旧只读目录文案另行修正，不能改写本次截图。

实测后文字修正：root目视截图发现shop-status仍称只读/仅供查看，与已开放购买按钮矛盾。改为商品目录及以可操作按钮为准，原能力限制说明保留。此修正发生在T099源指纹之后；不重写实测报告、截图，不重购来验证文案。
