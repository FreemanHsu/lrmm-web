# Web v1 · 登录到退出

[内容与装备](V0.10.md) · [区域与宠物指令](REGIONS_AND_PETS.md) · [HTTP 路由及字段](../internal/httpapi/api.go) · [浏览器连接](../../web/src/core/connection.js) · [18 个合成样例](examples.json)

## 请求与响应

各运行环境的地址见[本机配置](../README.md#本机开发与旧档)。服务接受同源 JSON 和 text/event-stream。登录请求在正文中传递 account、password 和 request_id。样例中的尖括号字段均为打码占位。凭据不得写入 URL 或 Web Storage。

每次同步先读 config。所有 POST 均需精确 Origin、application/json、X-CSRF-Token 等于 config.csrf 和独立防伪 Cookie。登录成功随机轮换防伪值，须重新读 config。会话及防伪 Cookie 均为 HttpOnly、SameSite=Strict、host-only、Path=/api/，名字含端口。同一 IPv6 主机的两个测试端口须使用隔离的浏览器上下文。S1 本机 HTTP 未启用 TLS。请求体最多 8192 字节，重复键、未知字段、null 与尾随数据均拒绝。请求号只允许 1–80 位 ASCII 字母、数字、下划线和连字符。

操作 ID 为客户端生成的唯一字符串，持久实体 ID、经验和金额为十进制字符串或不透明字符串，坐标为 [x,y] 整数，地图为三位字符串。epoch、version、entry_generation、事件 id 均为非负安全整数，耗尽前换会话。

1. GET /api/config → POST /api/login。验证身份后独占账号租约并增加 epoch，返回 selecting、槽 0–2、selection_id。并发新登录 409，不踢旧会话。鉴权失败 401 不泄露账号存在性。刷新走 state，绝不自动登录。登录丢回执先查已有 cookie 和状态，无会话则由用户重新认证，不能仅凭操作号恢复登录。
2. POST /api/characters/templates 在 selecting 只读。create 绑定列表代次、空槽、服务端模板，名称拒绝控制字符，再去首尾空白、做 NFC，限 2–12 个 Unicode 字母或十进制数字，大小写折叠后全服唯一，展示保留大小写。新建角色、位置、进度和回执同事务，提交后按租约发布列表，版本和 selection_id 自增。占槽、满槽、重名、过时列表分别为 SLOT_TAKEN、FULL、NAME_TAKEN、STALE_SELECTION，均 409。模板或格式错误 422。cancel 校验列表并撤销会话。
3. POST /api/characters/select 绑定 character_id、槽、列表和版本。验证所有权与租约。202 仅代表进入 entering。服务端核对地图版本、出生点和角色快照后才发布 ready 的 snapshot。首次入图 057，示例使用 (91,110)。地图不可用时回到 selecting、刷新列表代次并报告 SPAWN_UNAVAILABLE，禁止写入临时位置或同时进入两图。等待超时查询 state，不重发选角。
4. GET /api/events 打开后先缓存事件，GET /api/state 同一读视图取得快照与 last_event_id，丢弃水位内重复。流中每个 `id: n` 与 data JSON 的 id 一致。每会话独立连续编号，只向授权收件人发送。一批相关变化合并一个版本和一个事件，心跳为注释。页面仅接受当前连接对象及本地 generation。旧 epoch 忽略，租约被撤销时服务端关流。相同代次 id 跳号、版本不连续、跨图增量、缓存超过 512 条或断流均暂停输入，重开流并重取完整快照。全量 snapshot 可替换入图代次，普通增量必须同图同代。401 清空私有投影。S1 只依赖 phase、snapshot 和 character_selection，不要求旧网页的完整宠物、技能和封包屏障。Web 适配层需识别 mode=remake，使用 features 隐藏未实现能力。
5. POST /api/logout 拒绝旧代次。冻结新动作，完成或确认已提交操作、保存位置、释放角色并撤销租约，成功后清 cookie。失败返回可查询的操作状态，断线时不能向用户声称已保存。服务重启后旧写权失效，重新认证后才能读同账号记录。

## S1 快照与流

登录成功和 state 返回相同结构，characters 为当前账号的已占槽列表。模板字符串 ID 为 0–3，含义、外观及固定属性见[模板表](../internal/store/README.md)。客户端不能提交自定属性。state 包含最近 32 条已提交 receipts。选角与建角都需 selection_id。选角时使用 character_id 和 slot 双重核对。online 退出还需 entry_generation。latest.slot=0 表示队伍首位，与账号槽无关。S1 角色无装备、背包物品和宠物，尚无相关写接口。

登录起始版本和水位为 1。每个 SSE 是默认 message，含完整 state。建角只产生 character_selection，选角先发 phase，再发 snapshot 或失败 phase。服务端每 10 秒写心跳注释，订阅者队列为 16 项，满时断开。客户端不请求历史增量，重新订阅并取快照。租约有效期 120 秒，有订阅时每 30 秒续期，状态查询和已鉴权操作也会续期。旧 Cookie 返回 401，当前 Cookie 配旧 epoch 的新操作返回 409。登录、取消与退出之外，不依据单次 HTTP 成功直接绘制角色。

## 写入与未知结果

登录后所有持久写携带 epoch、version、request_id，世界操作加 entry_generation 和对象修订。校验身份在先。同账号、同一操作号按方法、路径、规范正文摘要比对，跨代也不得再次结算。相同请求返回已存回执并带 replayed=true，不同正文 409 ID_CONFLICT。重放旧退出回执不撤销当前租约。S1 同一租约串行处理，无独立 pending 队列，202 仅用于选角。重复检查早于旧版本拒绝，过期身份不得读取回执。已拒绝 4xx 带 committed=false，未知传输或 5xx 只允许查询。数据库写入结果未知时，下一次读取先锁定租约并核对回执，网页仅查 state，另预留 GET /api/operations/{request_id} 给 S3 起的持久资产流水，结果过期转人工对账，禁止换号盲重试。不可用能力 501，禁用路由 404。旧 arm/delay/fault 仅用于历史实验，resync 合入快照恢复，teleporter 和两条任务特例改走普通 NPC 与任务，buy-one 合并到 buy。

|后续动作|前像与权威判断|成功与拒绝的最小检查|
|---|---|---|
|移动、停攻、切图|成员世代、路径终点、碰撞及入口，整组先验后提交|按成员确认落点，任一失效整组拒绝，换图后一律废弃旧段|
|攻击、技能、拾取|实体实例、距离、冷却、掉落归属和槽版本|战斗结果与费用同版本，目标已换、掉落已取均无新增收益|
|背包、装备、商店、仓库|实例、槽、数量、报价版本、NPC 会话|旧新版差额与余额同时提交，满仓拒绝不扣款|
|宠物、合成、复活|持久宠 ID、阵位、材料、配方与费用|随机失败也留收据，查询不重复抽取。冲突配方禁用|
|NPC、任务、教学|菜单修订、任务实例、开关与物品前像|持有/消耗分开，完成与奖励唯一。对话过期不发奖|
|私聊与交易|收件人权限、双方报价和确认版本|仅当事人收取私有事件，改价清空确认，退出有明确取消或已提交结果|



## S2 扩展 · Schema 2

S1 的样例固定作为历史兼容输入。现版健康检查和 config 的 schema 为 2。选角读取原位，首次仍为 057。角色增加 entry_layer，content_version 为 2。只有通过地图发布包校验的普通格可存档。入图、自动走门后的新图都用 snapshot，entry_generation 加一。从源图走进触发格时先确认新图存档。

在线 features 包含 move、navigate、logout。POST /api/move 的移动示例为 `{"epoch":1,"version":4,"entry_generation":1,"input_seq":1,"action":"move","x":97,"y":110}`。navigate 将 x、y 换成 destination 三位字符串，stop 不带目标。200 只确认输入序号。相同租约按输入序号严格递增，迟到输入 409 STALE_INPUT，旧图 409 STALE_ENTRY，目的地不可走 422 BLOCKED，无路 422 NO_ROUTE。只接受已见过的正版本号，在线 SSE 推进不会让当前地图的连续点击失效。退出在当前入图代次内允许较早版本，返回实际保存版本。断流后查询快照，无自动重发。

每 50 ms 推进一次，变化时发布 world 事件。保留完整 state 和连续水位，静止无变化不发。world.motion 含 input_seq、target、moving、direction、destination 和 preview，后者最多四个相邻格。world.maps 为目的地列表，exits 为本图已开放出口，浏览器按需获取 /maps/三位图号/movement.bin，65536 字节按 x×256+y 排列，0 可走、7 阻挡。world.entities 仅含同图视野内其他玩家的公开身份、外观、等级、当前位置和短动作预览。离开视野从下一版删除。断流留五秒重订窗口，超时停止并移出视野。两分钟租约规则不变。

## S3 扩展 · Schema 3

地图内容仍为 2，战斗规则 [combat-v1](../internal/combat/README.md)。在线新增 game 能力。POST /api/game 使用 `{"request_id":"claim-1","epoch":1,"version":4,"entry_generation":1,"asset_version":0,"action":"grant","target":"gold"}`。grant 领取金币，attack 选怪物实例，stop 停攻，rest 切换休息，pickup 拾取地面实例，auto 切换自动拾取，stat 用 target 指定 str、dex、aim、luck 之一且 amount 为 1。所有提交都先查同账号回执，核对请求摘要，随后检查租约、来源图及资产版本。移动时钟造成的 SSE 版本推进不阻塞资产请求。拒绝实例失效、保护中、超距及背包不足，对应 INVALID_TARGET、PROTECTED、TOO_FAR、FULL。STALE_ASSETS 时先看最新快照。

成功 200 回应 request_id、version（新资产版本）、result（中文摘要）。GET /api/operations/原号 仅能取回本账号 game 回执，重放有 replayed。传输异常只查原号，404 无法断言未提交。同代次要恢复同一操作只能用原号原体。新 epoch 核实原号无回执后旧租约已失效。提交结果未知时服务器通过锁定租约并查回执判定，存储持续不可用时终止该服务实例，需重启后查原号。变更批次先提交再发布，自动步进也记录独立编号。最近 32 条供快照查看，单号查询不受此限。

基础普攻要求同图、目标存活、出手者处于射程内且直线通行。主人射程 5 格，宠物按本人列表的 attributes.reach 取 2 或 8 格。全选走 `attack`，`target` 是怪物实例，主人须能出手，各宠分开核距离。单主走 `hero_attack`，参数相同。单宠走 `pet_attack`，`target` 是出战宠的持久编号，`other` 是主人视野内的怪物实例。快照 `world.game.solo` 依次为空字符串、`hero`、宠物编号。攻击冷却按出手者保留，停攻不会清除敌方警戒。尸体短时留在附近，重新补位更换实例号。

客户端可先发移动，等待对应输入序号的成功回执及位置同步，仍须以当次的入图代次、资产版本和目标实例提交攻击或拾取。单主移动 `hero_move` 使用与 `move` 相同的 x、y，宠物在原地等候，超出视野或换图后重新跟随。常规移动、导航、全队攻击和停攻恢复跟随。单宠移动目标要求从主人位置沿合法路径十二步内可达。

world.game 仅发给自己，含 version、points、grants、auto、bag、target、rest、message、max_hp、max_mp、next_xp。公开实体只加 hp、max_hp、target_id。world.monsters 按视野投影怪物实例与动作，world.drops 仅列附近掉落实例、数量、坐标、保护及截止毫秒时间，mine 和 locked 逐收件人计算。普通掉物保护 30 秒，个人核心、个人材料和保底掉物保护至消失。全部 120 秒过期。手动拾取须在同格或合法一步内，自动只拾本人五步内的掉落物。死亡回 057 安全点并更新入图代次。

## NPC 交谈

保持存档版本 015。在线快照增加 `npc` 能力。交谈属于当前在线角色，离线时清除，只通过同源、带 CSRF 的 `POST /api/npc` 操作。交谈本身不写存档、资产或回执。每次传当前 `epoch` 和 `entry_generation`。

1. 点击人物后发 `{"epoch":1,"entry_generation":1,"action":"open","target":"shop"}`。同图横纵差均不超过 16 格才能打开菜单。成功返回 `target`、初始为空的 `branch`、正整数 `revision`、过期时刻 `expires`（服务器 Unix 毫秒）和当前是否在服务范围的 `near`。
2. 选择菜单时传 `action=choose`、同一 `target`、选定的 `branch` 和上次返回的 `contact_revision`（取 `revision` 值）。成功返回相同结构及新序号，旧序号当即失效。可以走近，不能自动成交。重新选分支不会延长有效期。
3. 玩家确认后，用 `/api/game` 原业务字段加本次选择的 `contact_revision` 提交。角色须存活、停稳，沿合法边至服务点最多三步。报价、单价、资产版本和各玩法校验仍须分别通过。工坊详情 `GET /api/workshop` 也检查当前分支和位置。
4. 关闭时传 `action=close`、`target` 和当前 `contact_revision`，成功返回 `{"closed":true}`。迟到的关闭不会撤销新选择。发出的资产操作仍按原号查回执。

|服务目标 target|菜单分支 branch|受约束的 game 动作|
|---|---|---|
|shop|buy、sell、workshop|依次为 buy、sell、craft 或 enhance。商人由当前地图决定|
|storage|storage|deposit、withdraw、bank_in、bank_out、pet_vault，以及从仓库发起的 pet_pocket、pet_team|
|assistant|pet|057 合成助手，办理下列三项宠物服务|
|pet|pet|pet_revive、pet_mix、pet_read。卷轴复活和随身操作保持独立|
|quest:任务号|quest|quest_start、quest_finish，须对应同一任务号|
|story:任务号:人物号|page1 至末页，再选 start、finish、step 或 look|quest_start、quest_finish 或 quest_step。look 只读|
|travel|travel|travel，按当前站点核目的地和价格|

057 德比的 `quest:1` 首次接取沿历史记录 T558 的顺序交谈。任务状态为 0 时，`open` 后连续五次 `choose`，分支依次为 `intro2`、`intro3`、`intro4`、`intro5`、`quest`。每次使用前一步的新序号。跳步或倒退返回 422 `INVALID_TARGET`，保留当前页。直到进入 `quest` 才能另外确认接取，交谈本身不改变任务。接取前关闭或过期后须从头交谈。已接取或已完成时直接选择 `quest`。其他旧任务沿用单次选择。

原位谈话使用 `world.game.story` 在本图提供的完整键、`pages` 和 `mode`。翻页须逐个使用新序号。共用脚点时可在菜单中选择对应话题，不能拿旧任务的谈话序号去交另一份委托。原位交单的 `npc` 必须等于当前谈话键，`target` 为同一任务号的十进制字符串，还须提供 `confirm=true`。旧任务入口保留原请求格式。

- `quest_step` 的 `key` 分别为 `ask`（交叶复问）、`pick`（采一枚）、`return`（退回背包里的错果）和 `read`（确认碑文）。同一段采摘可以逐次发起新订单，各用最新资产版本及新请求号。
- 交付 143、109 时，`key` 和 `slot` 是确认的宠物实例与从零起算的口袋格。任一不符均拒绝。保护、装具、是否石化以及 109 同种只留一只的条件由服务端复核。
- 所有回执都须匹配原请求号。原位订单还须核对回执版本恰为提交时的资产版本加一，且结算摘要非空。有疑义时只查原号。详见[人物与收付条件](../internal/quests/README.md)。

每个租约只有一项选择。序号只用于区分先后，不包含身份凭据。开启另一对话、达到两分钟期限、走出交谈范围、进入服务区后再离开、死亡、切图、最后一个事件流断开或会话结束都会使原选择失效。缺失或选错分支返回 `NPC_REQUIRED`，过期或序号不符返回 `STALE_NPC`，尚未靠近返回 `TOO_FAR`，移动中返回 `INVALID_STATE`。同账号、同请求号、同正文的已提交回执优先于上述校验。原请求含序号时，不能用新序号重写旧请求。面对面玩家交易仍使用 `/api/trade`。

## S4 扩展 · Schema 4

继续使用 /api/game 和同一套资产版本、回执。grant 增加 equipment、supplies 两个独立 target。split、merge、move 的 target 是背包实例号，slot 是从 0 开始的目标格，拆合用 amount。sort 整理，equip、use 指向背包实例，unequip 指向装备部位。回城沿用切图代次和原子落点。world.game.economy 含装备、重算属性、仓库、存款、定义及周边 NPC 报价。对方只增加 weapon 和 armor 两个外观编号。

buy、sell 传 npc、quote、十进制字符串总价 price，lines 每行有 slot、qty、单价 price，卖出再带 id，稀有确认 confirm。deposit、withdraw 传仓管 npc、quote、target 和 amount，bank_in、bank_out 传仓管、报价和 amount。到期、离开范围和改价分别返回 STALE_QUOTE、TOO_FAR、PRICE_CHANGED。静止在 057 每分钟更新一次投影，打开的交易单保留原报价至到期，重新打开取新报价。旧回执优先于报价判定。参见[交易规则](../internal/economy/README.md)。

## S5 扩展 · Schema 5

world.game.pets 是本人宠物快照，list 含持久 ID、种类、位置、槽、等级、经验、HP/MP 与上限、继承和腰带。可选 origin、sex、focus、petrified 为个体数据。state 区分正常、石化、战死与旧档待复活。base_level 和 normal_limit 是参考区间。attributes 使用当前主人下的战斗值，cooldown_ms 表示攻击间隔。pity 按种类记录未掉次数，mix_skill 记录旧成就，techniques 按档记录经验和基础万分率。previews 仅列口袋内已知的有向组合。world.pets 和 entities 各自的 pets 仅投影视野内的出战实例、类型、位置、阵位、等级、HP 条、动作和目标。独战不播主人攻击动作。商店增加 4、5 号货位。

沿用 /api/game。pet_grant 的 target 为 "2" 或 "85"，pet_read 使用配方书编号，其他单宠操作以持久实例号为 target。pet_team、pet_pocket、pet_vault 用 0 起 slot，已占时双向核验后交换。pet_revive 使用阿澜或合成助手的服务，price 必须与界面显示的 world.game.pets.revive_cost 一致，格式为十进制整数字符串。缺价或变价时返回 PRICE_CHANGED，不扣费，已提交的旧单仍按原号和原文查回执。pet_scroll 用 434。pet_hp、pet_mp 使用对应药水。pet_equip、pet_unequip 操作 1330。pet_mix 指定主宠和 other 副宠，提交带 confirm=true、price=String(cost)、amount=rate_bp，随机结果、经验和扣款同回执。pet_attack 的 other 是怪物实例，pet_follow 回到跟随。/api/move 增加 pet_move，以 target、x、y 指挥一只宠物，沿用入图和输入序号。新图重新跟随，不保存单独行走路径。参见[规则](../internal/pets/README.md)。

### 当前 015 宠物补充

- `pet_protect` 和 `pet_unprotect` 的 `target` 指向宠物实例。解除还需 `confirm: true`。本人列表的 `protected` 默认 false，客户端固定对比不改存档。受保护亲宠不能合成，交易报价及结算也复核，返回 `PET_PROTECTED`。解除不清除绑定。
- `pet_glasses` 指定口袋内存活合成宠 `target` 和背包中护镜实例 `other`。旧 `pet_equip` 仍取 1330。两件共用一个装备位，用 `pet_unequip` 卸回空格，满包拒绝。3306 的 `worn_ms` 记录已用毫秒，未出现视为零。本人快照含未落盘的使用时间。交易单、仓储、背包与宠装共用物品实例和时长。装备和个体保护能力分别见发布包 companions.timed_gear 与 companions.individual_protection。
- 已发现且可计算的配方显示训练投影，含双亲分别和同时培养到下次出生升级及天赋升阶的级数。实际资格、扣费和继承仍由服务器按最新资产核验。

- 在线角色用 `GET /api/pet-guide` 查静态物种与巡逻参考点。响应 pets 不含当前坐标、私有持有记录或配方。已读与已知配方随本人快照提供。pet_read 可用 "-1"、"-2" 阅读免费章，与原书共用接洽和去重规则。
- `POST /api/game` 的 group_attack 使用 target 怪物实例和 members 数组，列出 2 至 4 个不同成员。主人 hero 如参与须排第一，宠物用存活出战实例号。按首位核起手距离和射线，后续逐只结算。移动走 `POST /api/move`，有主人时用 group_move，纯宠用 pet_group_move，传 members、x、y。换宠后重新选择。
- 宠物列表新增本人可见的 attributes 和 innate。用 cast 传 key=innate、other=出战宠物实例，对敌时 target 指定怪物。见[天赋规则](../internal/combat/SKILLS.md)。

## S6 扩展 · Schema 6

world.maps 按连通区增加 walk，world.travel 提供站点 cell、near、cost 与 destinations。/api/game 的 travel 传 target 三位图号和十进制字符串 price。逐次验证站点、线路、费用与落点。旅行、回城及正常穿门均更新入图代次，旅行另写同版本 GP 和旅行记录。

world.game.skills 包含已学等级 levels、可用点数 points、定义 rows、当前读条 casting 及状态倒计时。learn 使用 key 学习或升阶，cast 使用 key、敌方技能的 target 怪物实例和宠技的 other 出战实例。先提交耗魔与受理结果，后续时钟决定技能是否被打断、命中或被抵挡。重查只返回首次受理回执。冷却与增益在当前世界内存计算，持久化学习、消耗和效果所改资产。详情见[技能](../internal/combat/SKILLS.md)。

world.game.quests 含 states、flags 及定义与进度合并的 rows。quest_start、quest_finish 均传 target 为十进制任务号字符串。状态 0 未接、1 进行中、2 已完成。继续使用人物资产版本和原请求号恢复。按[任务](../internal/quests/README.md)复查所在地图、三步可达范围、等级、前置、背包和口袋，完成时同事务写 quest:任务号 的唯一标记。任务、技能和开关仅发给本人。无用户提供的脚本执行入口。

## S7-A · Schema 7 · social v1

仅有在线角色、有效 SSE 订阅和 social 能力时可用。沿用同源 Cookie、防伪和严格请求字段。POST /api/social/view 只读，携带 epoch、entry_generation 及可选 before（十进制字符串，排他上界）。按收件人返回最近 50 条可读消息，按递增 ID 排序，more 只计算本人可读消息。另含 self、nearby、friends、incoming、outgoing、blocked、deny_strangers 及队伍、公会可用性。好友在线仅指在世界内有订阅，附近只返回同图 16 格视野内的角色名和 ID。

POST /api/social 携带同样的代次和 request_id、action。request、accept、reject、cancel、remove、block、unblock 的 target 为完整角色名。deny、allow 切换陌生私聊。clear 只提高本人全部频道的清除水位。send 指定 channel 和 text，private 另需 target。nearby 由服务端冻结当时视野，world 为全服，team、guild 需组织授权，announcement 仅限管理事务。每条 1–200 个 Unicode 字符，禁止控制字符。每角色每十秒成功发送至多 5 条，其他写入至多 20 次。操作摘要按角色与请求号去重，改文重放返回 409。重试不扩展原收件集合。

世界、附近和公告保留一天，私聊、队伍和公会保留 30 天，到期即不可读，发送时分批清理。首轮研发值优先兼顾离线留言和短期隐私。黑名单同时删除好友或申请，屏蔽对方历史，解除后恢复未过期且未清除的记录。浏览器每 1.5 秒获取本人授权页，发送后立即刷新。断流、切图或换号清除显示，废弃先前请求。聊天正文不写入世界快照、SSE、浏览器存储或操作回执。

## S7-B · party v1 和 pets-v2

POST /api/party 使用 epoch、entry_generation、request_id、action。create 自动成为队长。invite、leave、remove、transfer、mode 带 key（当前队伍号）及 party_version。邀请传 target 角色 ID 或 target_name 完整角色名，双方未屏蔽且同图或为好友，限已在线目标。移除、转交用 target。装备分配 mode 取 round 或 random。accept、reject、cancel 用 key 指定邀请号，60 秒过期。同一登录重复提交同号同体返回原确认。临时队伍和操作号只存在于当前进程，服务重启后解散，旧会话失效。

社交个人页增加 party。最多六席，断开最后一个订阅立即撤销在线资格，保留席位 120 秒。仅队员可见当前成员的地图、坐标和状态，离线时只保留名称、身份和期限。保留期届满或队长退出后按入队顺序优先交给在线成员，最后一人退出时解散。队长、模式、成员与在线变更推进队伍版本。每次加入生成新的内部成员期，队伍消息须带当前 team_scope 摘要，浏览器仅凭摘要不能加入或读取频道。本人离队后立即失去整个旧成员期的查询权限。

宠物私有列表保留原等级、经验和生命法力，另有 effective_level、effective_hp、effective_mp、effective_max_hp、effective_max_mp 和 next_xp。战斗和旁观用有效属性，战斗修改按比例换回存档。合成继承取实际等级，见校准。

## S7-C 至 S8-E · schema 008–013

浏览器命令和同源检查以 [HTTP 入口](../internal/httpapi/api.go) 为准。下表列出多人操作。共同写入字段为 epoch、entry_generation、request_id 和 action。角色授权每次在服务端核对。消息轮询、战斗反馈与管理数据分别返回，前端不能自行合并权限。

|入口|请求及结果|持久性和撤权|
|---|---|---|
|战斗与拾取|既有 /api/game 和世界时钟触发 贡献及收益。按同一怪物实例冻结成员、队伍版本、分配模式及主宠份额。当前默认近 10 秒、同图 16 格内有有效贡献|008 保留死亡、成员分账与掉落归属，角色加物种维度记录核心进度。012 用 forfeit_xp 单列经验容量不足部分。个人材料和核心全程保护，自动拾取只处理本人份额|
|POST /api/trade|invite 用 target 角色 ID。accept、offer、lock、confirm、cancel 使用本单 key 与 trade_version。offer 提交 gp、items 中的 id 和 qty、pets 中的实例号。改价清空双方锁定与确认|009 保留来源不明的旧资产并建立绑定期初。双方受约束的可交易资产和余额同事务交割，只有本人能查最近 50 笔。参见绑定和撤单|
|POST /api/guild|create 用 title、text。按公会 key 申请、撤回或响应邀请。管理动作校验 guild_version，按 target 或邀请时的 target_name 确认对象|010 保留成员职务和每次入会的独立权限期。成员退出、移除或解散立即撤销频道，重进只看新成员期。详见权限表|
|本机 /ops/|login、logout、read、preview、confirm 为同源 JSON POST，要求 X-LRMM-Admin 为 1。30 分钟登录期限，确认仅接受同一操作会话的一分钟预览。支持 create、enable、disable、announce、publish、rollback、backup、restore|011 发布与回退均追加版本，预览不写玩家资产。013 先登记归档意图再独立完成审计。快照内本次备份可处于 pending，应回源核对完成记录和文件摘要。恢复仅创建隔离新目录|

首发版采用 [v07 内容清单](../content/v07.json)。大整数余额与经验按协议字符串读取，宠物有效值与真实存档分别核对。游戏只通过 [受控入口](../deploy/README.md) 接入，TLS 签发给指定私网地址，游戏 Cookie 在 HTTPS 上启用 Secure，按端口命名且限 /api/，管理端只允许本机 127.0.0.1 的 /ops/。桌面旧版独立入口不使用上述权限。

## 设备端窗口偏好

`GET /api/config` 增加只读 `installation_id`，32 位小写十六进制。它区分同一源地址先后运行的数据库实例，不能用于认证、授权或判断存档兼容性。浏览器只将其与当前角色 ID 组合保存布局和按键。无有效标识时只保留内存状态。恢复到独立数据库后重新使用默认布局。会话标记、凭据和聊天内容不进入偏好。

## 私有战斗事件

已有内容和存档版本保持不变。仅在玩家本人的实时 SSE 中，`state.world.game.combat_events` 可含本次发布的表现记录。GET state、周边角色、回执查询和同一操作重放都不带此字段。旧版客户端可忽略它。旧版服务没有此字段时仍显示状态和操作日志。

每条记录带 `id`、`version`、`kind`、`source_kind`、`source`、`target_kind`、`target`、`amount`。id 为此次 SSE 事件号加冒号和从 0 开始的数组序号，version 为同一投影的资产版本。移动打断可不增加资产版本。实体种类为 hero、pet、monster，ID 分别对应玩家、出战宠物和怪物实例。pickup 的来源为 drop。技能带 key 字符串字段 skill。

| kind | 含义 |
| --- | --- |
| attack、cast | 服务器已受理攻击或施法。没有命中或奖励承诺 |
| hit | amount 为实际扣除的 HP。仅实际暴击或致死时才带 critical 或 dead |
| guard、miss、effect | 抵挡、闪避、控制或增益生效，无伤害数字 |
| heal | 技能实际恢复的有效 HP，满血时可以为 0 |
| interrupt、stop | 施法中断、停止攻击。目标失效时只提示施法者 |
| level | amount 为本次提交后的角色等级。points 为增加的属性点，省略时为零 |
| pickup | amount 为实际拾取数量，resource 为掉落模板号 |
| revive | 换图后只报告固定点复活与实际扣除的 GP，清空旧图表现 |

只消费当前租约、角色和入图代次下的连续实时事件。跨代唯一允许的提示为新图的 revive。初次同步、重连追平、后台和旧订阅的表现全部跳过。离开可见范围的实例不作数值推断。宠物战斗读数取有效属性，持久化仍按原比例转换。单次普攻的日志按剩余 HP 截断，完全吸收的反击记抵挡。此扩展没有新增玩家写入接口。

### 宠物保护与培养门槛

- 015 本人宠物列表的 `protected` 为可选布尔，缺省为否。固定对比只保存在当前窗口。保护不改变绑定、经验或出战资格。提交 `pet_protect` 或 `pet_unprotect` 时，`target` 是本人的宠物实例号，后者另传 `confirm=true`。保护中的任一亲宠或交易宠物会使操作返回 `PET_PROTECTED`，不扣费、不推进合成经验。
- 本人已知的口袋配方预览增加 `training`。其中 `owner_required` 是产物完全发挥当前等级的最低主人等级，`rank`、`mp` 取出生实际等级的天赋阶数和消耗。`next_level` 与 `next_rank` 分别给出首次提高出生等级和提升天赋阶数所需的训练增量。`main`、`sub` 表示只练一方，`both` 为双方各练的级数，每只最多练到 200。路径不可达时该项为 0。`next_mp` 表示可达下一阶的消耗，不能升阶时为 0。预测不改变实例或随机流，确认仍按当前报价及资产版本结算。
