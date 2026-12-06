# 当前持续任务
完整复现1707原客户端在现有测试服上的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，不报百分比；统一入口PROGRESS、FEATURES、CONTRACTS，历史逐任务与evidence保留。

## 当前代码与验收
- 主仓库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS。旧Documents/lrmm仅研究；本地配置/资源缓存可用。不重迁移、不发布、不覆盖他人改动。
- HEAD 976ccc5：购买实现与离线证据已提交；dc79bc5：T092当前806物品18字段及Zone执行镜像核验；此前b3aa530/T090真实目录验收、5eb8c1f只读目录实现。T093–T095购买实现已提交，root已顺序重启自有网关加载976ccc5。
- 已实服子范围：独立登录、既有移动/战斗/随机物品与自然核心、普通3704使用和partial恢复、固定自疗6lv5及partial恢复/原ef140/WAV95表现、NPC281只读、66商人目录。详情PROGRESS及T036/T063/T067/T074/T082/T090。不能推广至完整系统。
- T090：真实111商人66三次9C各21行/tax100，806 slots0/13 base100；同ID/刷新/关闭/旧epoch/自有恢复/正常重登通过，无9D、资产不变。057商人90与付费500GP返回路径仍未执行。
- T093纯双证27测试；T095整合16测试（含epoch/client/world/zone/flow逐一换代）；首次默认469Python+全部JS通过，无地图跳过。之后新增两项整合和T094 UI交错修复，最终471Python+全部JS通过，无地图跳过。
- T096独立复核发现关闭目录SSE先于购买拒绝HTTP导致UI卡锁；T094已修并36组Node通过。T097实际离线Chrome9组/API0通过的是修复前源；T100已独立复核补丁及重跑Chrome9组/API0通过，root目视确认截图。无真实购买验收。

## 活跃任务与文件归属
- root T095：公共网关/DOM/根事件、整合测试、集成审查、实服与SQL独占调度。
- T093/T094完成交付停止编辑，代码归root。
- T100已交付独立UI复核/离线Chrome，通过待提交归档，无18800/游戏/SQL操作。
- T098（原T097 agent）仅tools/check_shop_purchase_save.py及任务单，静态确定item serial/hero gold字段和固定只读核验工具，不执行SQL。
- T099（原T096 agent）仅tests/browser/test_shop_purchase_live.py及任务单，准备一次806购买Chrome验收脚本，不运行实服。
- 所有agent无真实游戏/控制台操作权；共享目录显式文件归属，不并行改公共文件/生成缓存。

## 运行与操作权
- 自有HTTP96304（scripts/start.sh，加载976ccc5，127.0.0.1:18800；工具75299仅线索），新进程offline epoch0。旧93333核对offline/cwd/parent后已停，旧parent退出，新SSH96303自有四端口。重启期间裸socket bind预检曾Address in use；未终止未知进程，随后start正常、lsof确认仅新自有监听。维护租约释放，无登录/游戏操作。操作前仍重查。不得重启远端或抢端口。
- 角色arlen1707最后111/(176,116)，金币4172224935，8宠=原6+自然419口袋1:3/1:4；30物品=19袋+11装备。3704槽18×986；6162槽5×1；107槽6×3；170槽10×1。HP/MP不作为本阶段持久断言。重要原宠/装备未动。
- serial历史基线t036-core-partial-sql.json；30库存t036-core-partial-inventory-sql.json。T090实时槽/种/数量一致但不冒充新SQL serial验证。
- T092 console正常退出/租约释放；新旧网关均尚未发送实服9D。未来仅普通806一件100GP买入不使用，保留原8宠30物品；partial恢复需单独记录新基线和有界步骤，不能自动再买。

## 下一步与保留范围
完成T100复核/最终默认回归→根审T098/T099→提交实现→核对自有旧网关离线并顺序重启→SQL固定只读before→一次真实806购买双证、正常下线/重登和SQL after→另做partial切点恢复。未知结果不重发、不把重登快照倒填成功。
完整功能入口盘点、全部地图/特殊机制、成长/其它技能/宠物管理合成、装备穿脱/其它经济、任务/活动/多自有会话社交、原Windows表现对照、长时稳定/跨浏览器仍未完成。结果2登录尚无真实样本；攻击后交互需同步重选为已记录临时差异。当前无必须用户介入的阻塞；不能将局部子范围完成当整体完成。

T098 root取得独占console/只读SQL租约：网关96304已核offline epoch0；固定账号id1/hero0，先只读schema再30物品serial/8宠serial/金币，与T090实时及T036历史比较。凭据仅内存，不改DB、不登录游戏。结束条件console退出及证据保存。

T098 before已PASS并归档：8宠serial、30物品完整身份基线与历史槽数/现金币4172224935一致。首次长schema读超时/下一短探针1045失败均保留；干净提示重试常量成功，短schema查询成功，未改凭据/DB。console退出，SQL租约释放。root即将取得T099唯一游戏租约：HTTP96304加载976ccc5，111/(176,116)，仅一件806/100GP买入不使用，原8宠30物品保护，结束正常offline及SQLafter。

T099实服命令被自动审批拒绝，进程未启动/无9D：review将100GP普通NPC购买判为需用户具体确认的经济存档变更，并援引“付费内容先确认”。已向用户发出仅1件806/100游戏GP的授权问题；不能绕过拒绝或改用间接调用。游戏租约暂不执行，HTTP96304仍预期offline，需只读复核。继续T101离线探针及其他独立工作，整体目标仍active，不能把阻塞当完成。

并行可推进：T101独占purchase_recovery浏览器探针/对应unit/task，仅离线准备第二件partial切点，禁止任何实服执行；第二件尚无具体批准，不能因脚本完成自动购买。T102独占inventory-split-merge研究/工具/任务；T103独占pet-summon-storage研究/工具/任务，均纯原版静态，不碰账号/公共实现。root只读已核HTTP96304 offline epoch0/packet_counts空，确认自动审批拒绝没有产生登录或9D。

T104 root修复已复现的既有经济发送取消悬挂、timer的client/world/zone隔离缺口、unknown被迟到库存/HP观察器升级。4新增测试含独立交错由失败转通过；全默认493Python+全部JS通过，无地图跳过；T101 agent小范围独立复核通过。公共源码已变化，T099旧digest不得再直接执行；未来获得授权也必须提交/重新加载已验版本并生成新digest。当前HTTP96304仍976ccc5offline，不加载磁盘变更。

T101恢复探针与18离线测试已root审查/独立交付；要求真实T099通过及T098after才可运行，目前二者尚不存在。T102/T103仅静态研究仍进行。

T102静态交付root全四源/十锚/三SCT复验PASS；拆分复制serial、stack serial可0、超容量不自动截断、满目标正q可能交换。T105新上下文短期agent仅gateway/inventory_transfer.py+unit+任务，固定普通3704纯split/merge；T106计划独立UI模块，root后端/DOM整合。API契约已写CONTRACTS，尚未开放/未发83。最新代码9502dc4（T104/T101），运行HTTP仍976ccc5。

T103已交付且root四源/25锚/9分派复验PASS；T107新短期agent仅pet_control纯codec+unit/task，不改公共状态或开放宠物操作。T103“当前无可用测试宠物”为本批保护所有原8宠的测试约束，不是原环境功能不可用证据；后续管理验证须逐项确定样本与操作范围。T106独占新inventory-transfer-ui.js+JS/task，DOM IDs在任务接口；rootT108未接线mixin已创建，公共路由尚无transfer。
