# T1797补审 · 357/5917最小可持续整理

主 agent追加要求：审查已有整堆移动、357自动堆叠，以及5917沿原出售规则的最小扩展；允许证据目录候选patch/离线测试，不修改生产。本补审仍零联网、SQL、进程、缓存操作。结论是：**已有移动与357自动入堆不用扩产品；5917单件出售是有原规则依据的最小清槽候选，但当前配置证据缺失，暂不生成可误启用的白名单patch。**

## 现有支持的精确边界

1. `gateway/standalone.py:1286` 的 `move_inventory` 读取完整当前源，与expected完全相等；目标须空，发源count整堆。`InventoryMove`保留item/count/option/option_level/synergy/synergy_level，duration按既有服务器流逝规则处理。没有357/5917 ID白名单，也不要求option为0。因此二者都已有整堆移空槽入口；5917随机附加属性不应妨碍此入口。网页`selectInventory`/`previewInventoryMove`同样绑定完整源与空目标，没有物品族筛选。不同ID占槽交换仍由`plain_single`要求count1与五附加字段全0，不能混为一谈。
2. `OrdinaryPickup`接收当前kind0/drop ID/item/count/cell/generation，session与页面未用拆合profile筛选item。服务器给已有357堆增加count1时，模型只准该槽count增加且原附加字段不变，配本人87即可确认；不会发83手动合堆。因此 **357自动堆叠在当前客户端路径已通，未受13项手动拆合profile限制**。这不等于本轮服务器一定选该堆，也不替代357实际合堆/满堆分支样本。
3. 手动拆分/合并357仍未开放，整堆移空槽不等于释放槽。357原上限999，原价0；当前售卖模型要求正收入，不能为清槽伪报售价。保留一堆357可有限控制占槽，但不是无限可持续清理办法；任务2已完成，不能重复交叶当销毁入口。
4. 5917已真实出现在地面：`t618-pet-leaf-actual02/report.json` `/steps/4/state/world/drops/5`、`t627-pet-cycle-actual01/report.json` `/steps/6/state/world/drops/9`、`t1718-second-map023-growth/growth-safe-events.json` `/55/drop`。这些只证明历史地面可见，不能当当前drop、取得/保存或当前配置价格证据。

## 原固定物品行与5917出售候选

只读原`root-read.raw`中已经SHA固定的s_item.MYD，按T372既有50字段schema读两个确切记录，并核原item.sct SHA。完整字段、hex、SHA和SCT列保存在`cleanup-probes.json`。

|字段|357|5917|
|---|---:|---:|
|MYD offset|45487|338259|
|price|0|2750|
|type|0|1|
|maxCnt|999|0|
|duration/duration_type|0/0|0/0|
|restrict_type|6|2|
|make_synergy_type/level|0/0|0/0|
|原客户端SCT列19/20|0/2|0/2|

表内357 type=0；客户端restrict列与服务端restrict不强求全值相等，二者bit0均0。5917客户端列19非2且restrict bit0未置，符合T372原客户端售卖选择条件；服务端5917无时效/maxCnt0/普通type1，与现普通5904..5910相同机制。按原静态price2750及历史NPC90 ratio50计算为1375GP，只是**静态候选值**，不能当新报价。

T372已证9C mode1只给sell_type与sell_ratio，不返回每件物品服务器价格。因此“当前看见NPC90或5917掉落”不够启用可信售价。本次对既有docs/evidence配置/源码/报告按5917结构字段精确搜索，找到地面记录，**没有找到5917的当前配置观察行**。T378实际配置仅覆盖5904..5910，不得复用其SHA虚称5917已核。

主 agent如选择推进，缺失证据最小集合是5917唯一当前配置行：`idx,type,price,maxCnt,duration,duration_type,restrict_type,make_synergy_type,make_synergy_level`，要求完整、非NULL、唯一且符合普通非时效单件资格；来源/退出证明应沿既有固定配置观察规范。无需重读账号表或全物品表。NPC90已有服务原证可以复用，实际销售仍重开fresh9C；本子任务没有编写或执行SQL。若得到差异值，按实际差异停审，不用原2750覆盖。

## 拿到当前证据后的最小改动面

不是只改一个provider即可：

- `gateway/shop_sale_price.py`：增加唯一5917可信profile，证据SHA单独绑定；保留旧7项来源，不把整个price表证据改指新单项。
- `gateway/shop_sale.py:_PRICES`：纯意图目前硬编码7项，需允许同一精确可信5917价格；继续count1、普通五字段0、正收入/GP上限、精确85→BE。
- `gateway/shop_sale_session.py:PRICES/_sale_profile/_quotes`：当前也有7项硬编码，必须同源一致，不能只让UI报价而后端拒绝。避免扩大到任意HTTP价格或所有type1。
- `web/shop-sale-ui.js:itemSupported/receiptValid`：目前硬范围5904..5910，不能只改provider；新增精确5917，不接受5911..5916等中间未知ID，当前能力/报价与历史收据继续分离。源附加属性非0的5917继续拒绝销售，这不影响整堆移动。

必要离线验证应涵盖新5917普通单件的报价/源清槽+BE、其它ID不开放、附加字段拒绝、错误价/漂移/只有85不confirmed，以及旧7项不退化；正常页确认后再由root选一次真实自然5917拾取→回镇售卖→返练级区。无5917自然掉落则记录partial，不无限farm或凭空造物。

当前未产出生产候选patch：所缺是信任来源，不是编码工作量。若只做现支持范围，可完成补给与357拾取自动堆叠/两类移动整理，但必须把“197掉落长期清槽”标为未完成；卖一件旧5904不能替代它。

## 本次验证

`python3 -B docs/evidence/t1797-daily-supply-route/check_cleanup_offline.py`执行6个纯模型探针通过：357整堆3件移空槽、5917普通单件移空槽、5917非零option移空槽均要求两槽观察；357已有堆2→3+本人87确认；357并堆属性变化与其他拾取者均conflict。同时断言357/5917均不在手动拆合及可信出售profile。合成数据只存在脚本内存，没有socket/transport。

产物`cleanup-probes.json`含完整原行及12份源码/原契约SHA。`check_cleanup_offline.py`只写本证据目录，不修改产品；此次没有新增实服、保存或UI浏览器验收。

## Root追加：5917当前配置候选（仅准备，未执行）

已准备 [check_5917_configuration_candidate.py](check_5917_configuration_candidate.py)，复用`tools/check_npc_sale_configuration.py`的原`run/run_console`，进而复用原凭据读取、SSH stdin/受控console、三次fresh offline核对、source漂移核对、正常console退出及脱敏异常处理。只在候选进程内替换固定QUERY、严格parse和source函数，不修改旧工具/REMOTE、没有独立SSH实现。候选`main`只新增明确`--root-reviewed`门和正确T1797报告身份。

唯一外层SELECT仅取`S_Data.s_item WHERE idx=5917`的9字段与marker1797、一个同ID有界COUNT标量列；row LIMIT2/count内部LIMIT2，必须恰一行且count1，避免重复/缺失被数字过滤吞掉。COALESCE(NULL,-1)后仍严格拒绝NULL/负数/越界；不同合法当前值原样保留并列difference，**不自动变成可售或生产启用**。不读NPC、存档、凭据表、概率表或任意参数ID；没有数据库写。

root最小步骤：

1. 顺序审本候选及其4项离线测试、既有T378 transport；取得独占操作权并核当前正常offline/三连接关闭、当前gateway来源与加载源、没有其他同账号操作者。没有这些fresh事实则不要执行；本子任务不提供或复用旧PID/epoch。
2. 重算`python3 -B docs/evidence/t1797-daily-supply-route/check_5917_configuration_candidate.py --print-source-digest`。本次离线值为`b53730d508ef659089904af5f26712901c03b7033c895042bcbb503a64c63779`，9份原依赖加候选/测试共11份纳入来源；源码变动须重新审算，不硬套旧值。
3. 仅root在正常offline时调用候选的`--root-reviewed --exclusive-root-lease --execute-fixed-query`，并显式提供当前`--gateway-pid`、`--source-commit`、`--loaded-source-commit`、`--source-digest`、`--expected-offline-epoch`、`--expected-close-epoch`、`--expected-retry`、既有凭据说明路径`--setup-doc`及全新`--output var/t1797-5917-config-actualNN.json`。沿既有工具输出路径规则，不能覆盖旧报告。参数中只有说明文件路径，不放密码/账号内容。
4. 核报告configuration_observed、正常console_logged_out、三次offline相同、source无漂移、idx5917/count1及全部9字段。配置差异单列；即便完全匹配也不代表运行内存或真实售价/交易。未决不重试，先核console和offline状态。只有root独立接受新配置来源后才考虑上文四层sale候选；357仍原价0不开放正收入出售。

实际已执行的只有4项离线unittest（0.001s、全部通过）和`--print-source-digest`；缺参数/未review/混合mode均在进入adapter前拒绝的测试使用mock网络边界。**没有调用实际执行分支、读取凭据、18800、SSH或SQL。** 输出仅上述摘要；无新当前5917配置结果。
