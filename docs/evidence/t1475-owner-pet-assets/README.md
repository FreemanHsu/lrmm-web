# T1475 · 主人2/lv7→现有active0/543，同entry完整资产候选

候选已完成有限离线核验，未运行游戏、登录、网络、SQL、浏览器或服务；不证明实服成功。只在本目录写入，无公共文件修改。基于 `92b39c05` 与 root 当前集成；最终公共 proof 集成及整体 source/lease 冻结仍由 root 负责。

## 接口与复用

文件 `owner_pet_positive_assets.py`，类 `OwnerPetPositiveAssets(fresh, rows)`。构造只接受完整当前 fresh 和自该次入图前开始的有序原 RX；历史866→fresh归属/长墙钟/timer桥不在此类中。直接导入最终公共 `test_self_effect_family_live.owner_pet_positive_proof/target/http_budget`。未集成时报 ImportError，不自动加载历史或候选。`cast_proof`就是同一 T1473 函数对象，不是第二套独立成功证明。

```python
assets = OwnerPetPositiveAssets(fresh, rows)
assets.observe(fresh, rows, requests=report['requests'])
# 已证明实际 fresh 必须立刻首次 observe；精确冻结原 login/select 两行。
# 然后 root 可将 assets 交给 run_owner_pet_positive。
proof = assets.cast_proof(before, candidate, actual_body, full_rows)
assets.cast = proof                 # 只有双证完整后赋值
assets.observe(candidate, full_rows, requests=report['requests'])
# 同entry硬刷新后照常 observe；不重发、不新建 guard、不清 requests。
```

首次 observe 要与构造 fresh 全字段相同。如果 root 构造后又读到一个晚快照，应先 observe 原 fresh，再 observe 晚快照。收到候选但 proof失败时不能赋cast或继续业务；原候选由root保留。

返回 `epoch, full_assets_verified=True, entry, events, raw_count, effect_observed=False, persistence_verified=False`。每次重验已保存proof及完整before/after资产端点，冻结proof与HTTP原前缀。只允许login/select，随后最多一次真实同body owner-pet-positive；正常logout在root close之后另审，不调用在线observe。

复用T1413 `entry_proof`（原66/八67/68/43/44/4A/46、已证46双捕获）、`scope`、`owner_packets`与完整PetLifecycle，counter_learning_assets `prefix`严格原顺序/时界，dye807 `command_writes/heartbeat_progress`将真实None空heartbeat和业务分开。使用full_assets后替换为完整owner与完整PetView重放结果，补回其原来不含的entity/cell/budget等。没有实例化slot2 CompletedSevenAssets，没有借用heal HP/MP通配比较；T1436 continuation只用于理解历史桥边界，生产候选不导入它、不改其原900秒门。

## 精确保护与拒绝边界

固定slot0/057、既有八宠与active0/1/2资源543/2035/2034，完整current PetView、同entry/epoch/retry、全部latest位置/代次精确。每个实际宠BC/BD经真实生命周期重放，14stats中仅10/11可有原包支持的有界上升；其它stats、synergy、budget、全部120B origin、装备/三3709时长、所有非目标原记录不变。前后降后升也拒绝，不能只比末值。

主人全14stats/free_points/budget/entity/cell和完整player投影严格；唯一下降是同T1473 proof原行、同前像的相邻60MP。其它主人BC/BD仅自然上升。结果后继续保护，第二下降拒绝。所有包裹/装备/九个已知timer逐字段精确；同entry不扣时间、不改比较副本以隐藏差异。GP/SP/XP/skills/quests/完整44与synthesis均保持。`pet_operation`与`skill_operation`有明确精确比对；冻结源码 `_scope` 第65–66行还逐对象比较 `inventory_operation`、`inventory_previous`、`shop_operation`。这不是对所有业务 operation/history 对象的通用完整检查；其余未枚举业务由root当前门与原包/POST预算约束。

同entry180秒，初始send64/69各1，成功后只增加send98一次，heartbeat≤7并按30秒增量上界。所有后续zone RX计数与实际原行数绑定。初始capture重复由entry原规则解释，不泛去重。99只能是保存proof那唯一匹配成功行；45/85/移动75/新67/入图/任意未知业务包均停止。允许已审纯远端可见包6A/6B/6C/6D/76/77/78，不将其当任何结果证明。

快照边界采用完整已见prefix保持；晚补行若时间恰等于已观察snapshot.bridge_ms，明确以“时界不明”停止，不猜它属于之前或之后。T1476正在单独审T1473边界；本守卫不悄悄放宽。foreign epoch在当前interval出现拒绝，不能拿重连后的包继续旧guard。

## 正常关闭后的尾包

`assets.tail_proof(last_verified_state, all_rows, end_ms=actual_close_bound_ms)`：last必须等于最后成功observe的完整快照；end_ms是root实际同桥clock有界结束，仍在初fresh180秒内。只接受该快照后的同epoch、实际有序BC/BD自然上升；任何新99、死亡/非vital/预算改变、转图、换代、其它尾包均停待root独审。

返回原tail行、独立派生owner/pets/events，并明确 `complete_public_snapshot_after_tail=False, full_assets_verified=False, persistence_verified=False`。不修改原最后快照、不生成晚到的完整快照，不把socket close当保存ACK。root仍必须独立核完整normalclose/角色与连接归属、请求总数/EOF/source/lease和结束时刻。若尾为空，也不因此声明存档。

## 有限检查和原失败

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1475/check.py`。check04：8组通过。真实PetLifecycle与OwnerPetPositive模型；两种MP/99顺序、自然原BD与结果后增长、缺证/额外扣MP、原120B/非目标代次/非vital/预算/九timer/全经济技能44、未知包/计数/heartbeat/跨entry/HTTP重发、proof前像隐藏资产变化和尾包分别核验。

夹具复用T1436已明确synthetic的new_fixture（从历史866材料合成新900入图）；新施法/99/MP全部synthetic。历史原866不是本次fresh许可，也不是强击成功实际记录。测试进程仅将T1473四个原纯函数和其原POST常量AST安装至public module；生产候选无此fallback。最终root必须在集成后的公共文件上运行本有限组合核验，不能把AST装载称最终部署组合。

check01原失败：初稿冗余检查错误使用pets_complete等不存在字段；实际T1473 selector已严格核四个snapshot_complete字段，删除此错误重复检查，未降低实际门。源码原稿assets-before-check01.py保留。check02原失败：测试AST抽取漏固定OWNER_PET_POSITIVE_POSTS；仅补其原Assign，原测试check-before-check02.py保留。check03/04通过，无实服失败被隐藏。无持久保存、宠效果持续/收益、跨entry生命回退修复或Windows对照声明。

## 来源冻结

`source-pins.json`记录本次实际import的仓库Python源码、直接合同/候选proof/真实模型/测试及synthetic fixture引用的源manifest和历史压缩资料SHA；`sha256.json`记录独占产物。`EXTRA`仅直接入口，不冒充整套执行closure；root正常source收集仍须包含所有gateway/browser间接模块、T1413及本守卫与最终公共proof。最终root source冻结和实际前像认证不由此候选替代。
