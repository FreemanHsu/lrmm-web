# T800 · 正常取得875/201与背包装备附加属性有限流程

2026-12-09；root分派基线 `eaa8e43`。只交付指定新测试与本记录；无提交、分支/worktree、公共模块或共享helper修改。代理只读代码与做纯检查，绝不执行实服/API/SQL/Chrome、读取凭据、控制进程或配置缓存。root在T799地图操作释放后独占执行；本文件不是实服通过报告。

实现 `tests/browser/test_equipment_enchant_live.py`，直接复用 `OwnedSession` 的源冻结、唯一请求ID、一次性精确POST、真实导航、快照与正常退出；复用染色/技能驱动的完整资产提取和差异记录。已读CURRENT、CONTRACTS的T792接口、T790/T792/T798、当前三行配置核验与两NPC/sale配置证据、正常普通购买/仓库金币/染色驱动。历史slot2 `[94,110]`、GP2786212、12背包只是背景，不当作执行期余额或槽位。

## 有限玩家流程

1. 正常角色选择登录自有slot2 `1707120702`，只接受057、type0、六口袋宠、无装备、无战斗、完整背包/技能/任务/44/合成技巧。初次全资产为本次前像；201/875必须均不存在，至少两个空背包槽，否则不扩范围重试。
2. 正常商店面板依次读取NPC33与57的当次9C，唯一kind2/201或875，数量固定1，分别单价不高于2500/5,000,000GP。`base_price`作为已由服务器报出的实际单价，原tax_ratio完整绑定，不再次乘税。关闭两目录。NPC原坐标仅规划提示33 `[97,95]`、57 `[97,104]`；真实实体身份和完整权威移动路径必须在16格服务范围。
3. 正常接近84 `[72,82]`并打开已有账号共享仓库。由新目录和当前角色金币建立总财富账本，不用约4.2b历史余额补值。若当前GP不足两单当次报价合计，最多正常取回3,000,000GP一次：预览、取消零POST、再次预览、显式确认；要求额度可行、精确BE/F8双证、完整原目录仅stored_gold和revision预期变化。资金仍不足、非已拥有仓库、资产或证据异常均停止，不开通/扩容/存入/补偿。余额足够则只读仓库，不取款。
4. 依次重开33/57商店，各自报价、税率及完整商品行必须与首读一致，否则停止。各购买1件普通201/875，均预览取消一次再确认，唯一9D及实际85/BE、对应同epoch收据。目标槽依据当次首个空槽，只有完整八字段普通记录才继续。每单后关闭目录，不穿戴201，不允许目标既有附加字段导致的保守购买拒绝进入重试循环。
5. 所有服务关闭后，从正常背包两select预览875→201，取消零POST，再确认唯一C3。等待实际材料85清槽、C4 `01 00 target`、目标85 option/level=1/1全部归属于本意图，才记confirmed。完整其他资产不变，金币无额外扣款。
6. 完成态仅一次 `/api/resync`，新会话只允许64/69发送，核全资产；正常退出后重新选择同一角色，新会话先核64/69和全资产，再正常接近84读仓库，核总财富=初值−两笔实际报价及完整目录。关闭仓库、记录final_assets、正常退出。恢复快照不补旧ACK。

每个接近动作上限12次真实移动，共六段上限72次；全流程15分钟边界。导航/资产检查只能阻止后续动作，不能虚构实际位置。初次读取两个报价、仓库读取及购买后均存完整state；每个经济动作还有单独before/result/confirmed。全资产对比包含装备、背包、六宠完整已解码稳定字段/全部stats、技能、任务、44与合成技巧；主人MP只允许初值至当前max的自然恢复，原值/每阶段差异仍保留。原始完整state保存所有宠物record_hex/raw_hash等供root复核。

## 精确POST与停止行为

所有POST均经既有 `OwnedSession.guard` 在发送前比对完整body；带新request_id者必须唯一规范UUID，先消费一次性arm再发送。只有读状态/静态资源/SSE允许GET。无自动经济重发。

| 入口 | body（每阶段从当次权威值形成） | 正常次数上限 |
| --- | --- | --- |
| `/api/login` | `{select_character:true}` | 2 |
| `/api/characters/select` | `{epoch,selection_id,slot:2,name:'1707120702'}` | 2 |
| `/api/move` | `{epoch,actors:[{slot:0,generation,target}]}`，原导航规划 | 72 |
| `/api/shop/open` | `{epoch,request_id,npc_key,expected_resource:33或57}` | 4 |
| `/api/shop/close` | `{epoch,request_id:当次目录请求ID}` | 4 |
| `/api/storage/open` | `{epoch,request_id,npc_key,expected_resource:84}` | 2 |
| `/api/storage/close` | `{epoch,session_id}` | 2 |
| `/api/storage/gold` | `{epoch,request_id,session_id,generation,revision,direction:'withdraw',amount:3000000,expected_gold,expected_stored_gold}` | 1，可为0 |
| `/api/shop/buy` | `{epoch,request_id,npc_key,expected_resource,revision,slot,expected:{kind:2,resource,base_price,tax_ratio,quantity:1,total,profile_id}}` | 2 |
| `/api/inventory/enchant` | `{epoch,request_id,material_slot,expected_material,target_slot,expected_target}`，两完整八字段 | 1 |
| `/api/resync` | `{epoch}`，完成态 | 1 |
| `/api/logout` | `{}` | 正常2；失败仅清理当前自有连接 |

每个经济请求后只等待该UUID非pending结果，任何拒绝、未决、冲突、HTTP错误、换epoch、原包缺失、源漂移或意外资产变化立即终止后续流程。`finally` 复用正常自有logout，不尝试撤销消费、换物、补偿或重新购买；报告保留失败和最后快照。服务未决时直接正常退出自己的连接，不伪造close成功。进程/PID及操作权由root登记，脚本只接受明确PID attestation，不自行探测或控制进程。

## 运行与证据边界

纯检查：`PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_equipment_enchant_live.py --self-check`，只用内存合成数据检查报价上界、不重复计税、C3槽顺序、三证状态机及85/BE/F8/C4解析。不产生实服验收证据。

root审阅后执行：`PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_equipment_enchant_live.py --execute --gateway-pid <当前独占PID> --output var/t800-enchant-actual01`。输出目录必须新建；复用root已启用的 `var/transition-packets.ndjson`，按本轮起点归档非认证原包。不得在T799活跃或共享源继续变化时执行。

成功标记仅 `observed_confirmed_requires_root_asset_review`；root继续复核所有快照/账本、截图与原包，并按需要一次选定SQL核存档。未声明Windows、真实拒绝、随机强化、更多配方、未决切点、201穿戴、仓库存储物品/宠物详情或重登后再次购买已附加201的支持。本任务不以预期值代替服务器结果，不改变原版成功率、职业限制或配置。

当前检查状态：AST语法与`--self-check`通过；额外只读复用T764 actual05最后完整历史快照验证新资产检查器的字段形状，原样通过、注入金币/口袋宠stats变化均拒绝。该检查仅历史形状与内存反例，不是当前新实测。未运行Chrome或实服、未触碰root改动。交付后停止，由root统一验收与调度。

root审查补正：普通购买生产适配器仅允许tax100，因此driver读取两报价时即严格拒绝其它税率（避免先取款再遇不支持税率）；纯检查追加0/50/101/731/bool拒绝。此处不研究或扩展税率舍入机制。

root actual01源0c701d3，416→417正常退出：初始当前GP2786212/仓库4199989900；唯一取款3000000，BE/F8双证confirmed，携带5786212/仓库4196989900，总财富4202776112不变。未发任何购买或附魔，13HTTP均200。随后购买201预览脚本对非堆叠max_count1的固定数量栏调用fill，违反现有只读UI语义而超时；root修订为校验disabled且值1，只有875填写数量。完整资产仅GP+3000000，无其他变化。保留实际01失败/唯一已完成取款证据；下一轮新鲜余额足够就不再取款，不能重放已完成操作。

## root有限验收 · 2026-12-09
actual02源2bec4ca：取得201/875各一件、预览/取消、唯一C3及三证、完成后恢复/正常重登、422正常退出全部完成。actual01已确认300万取款保留，actual02无重复取款，总购买支出5002500GP。T802独审后root检查代码并复跑，无未解释差异；34完整快照与原包、截图目检及一次18字段只读SQL核同。真实拒绝/未决切点/随机机制/5910实用和Windows不在本次范围。网关、SSH均关闭，操作权释放。见t800-root-acceptance、t802-enchant-review-root、t800-enchant-save-01。
