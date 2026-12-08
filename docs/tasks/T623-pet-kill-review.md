# T623 · T618真实宠物击杀有限独立复核

仅复核已归档 actual01，不运行实服，不修改原报告。本任务只新增此文件；未使用 Git、网络、API、浏览器、SQL、进程控制、配置或共享缓存。已读 CURRENT、T618、T619；采用现有解析契约，不扩大原版研究。报告声明冻结 `8c865dd3296d0e931e6bf00ab449e423f9101473`，本次只读计算其 `source_sha256` 全218文件，全部匹配；未另行证明历史进程加载内容或 Git HEAD。

**结论：可有限接受一次双成员真实移动反馈、一次当前自有 active0 对当前197目标的普通击杀、其后自然357出现的观察关联，以及本次权威成长/金币变化和 owned cleanup 关闭。不可接受为完整采集、召回、恢复或持久化成功。** 原 `status=failed`、`fights[0].kill_verified=false`、`normal_close_verified=false` 均保持；失败是比较器要求伤害必须先于死亡/成长，与本次实际包序相反。

## 证据固定与定位

以下均为本次读取文件字节数与 SHA-256，不复制大报告。原包定位为一基行号；报告定位使用 JSON 路径、SSE `id`（不是数组下标）。

| 文件（相对 docs/evidence） | 字节 | SHA-256 |
| --- | ---: | --- |
| `t618-pet-leaf-actual01/report.json` | 1930943 | `0d30bafbd831be97158bdb076b8646be7ed2525442fdcd3fd3682c33393a4ffd` |
| `t618-pet-leaf-actual01/transition-packets.ndjson` | 11057 | `507157a2ef09fd8deb2b706e359f8728130fcea6d511f9307dac9664dd37d952` |
| `t618-offline-final-state-01.json` | 13414 | `5e1508f3727c28958a0758fc626166a48980521ac6668d38229d23187bef854f` |

103条原包全部 epoch226、received_ms 严格递增；141条归档 SSE 的 id 严格递增。两张截图文件哈希与报告一致（1453150/1459956B），本复核不以截图作逐帧视觉验收。完整状态 canonical SHA 使用 UTF-8、ensure_ascii=false、sort_keys=true、separators=(',',':')：`steps[step=entry_226].state` 为 `0f27049c7fd142c3f00e26ada20200ff49b1d97ebf8fffba9615d17cb9fea768`；`before_owned_cleanup` 为 `c65a2f45e7251e174995223471a2acabdfd2db7dcbdae65607a1d9e133e273fb`。

## 请求、目标身份与真实移动反馈

`requests`、200响应、`budget.counts`及终态 packet_counts 相符：登录、slot2选择、move、actor0 attack、logout 各一次；zone发送72一次、7A一次，无拾取/召回/恢复请求。登录epoch226/retry0，选择1707120702，地图023，主人entity22，active0/resource208/generation1。HTTP记录不是发包body抓包；唯一发送次数有独立网关计数佐证。

第一次导航候选 `4:179` 的实体 entry_generation1失效后，只保留导航用途。实际攻击绑定来自 raw L30 的重新进入目标，resource197、HP64、entity entry_generation15；`requests[3].dispatch_observation.original_target_binding`、`fights[0].target`和SSE id123/126/127/148及关闭前实体均维持15，未混同地图 collision entry_generation4。请求未原子验证（`dispatch_check_atomic=false`），但观察到的后续同目标记录无代次变更，不推广成通用无竞态保证。

`walks[0]`和SSE id84/id86：共同目标[184,133]，主人slot0/gen0与宠物移动slot1/gen1从[180,145]起，motion_revision均1、request_id82、deadline289561084、budget均4；各自 received_ms 为2125688361.384791/2125688375.279333。宠物静止seed原budget0，首76反馈budget4，原120B与PetView budget仍0，没有改写原记录。攻击后SSE id120给出宠物[184,133]→[190,124]、revision2、budget4，进一步证实宠物已到达首次共同目标并继续追击；主人精确到达末格无另包证明。

**移动证据边界：** `gateway/standalone.py:346` 的本次归档白名单没有75/76，也没有46/BA；不能声称已重解这些原body。移动来自 `wire_update`、快照、计数（75一次、76两次）及已匹配源码的 `decode_update`/派发路径联合确认；不重建或伪造缺失body。无本次stop、断线后新移动或逐帧动画验收。

## 原包与SSE实际顺序

| 原包行 / SSE id | 内容 |
| --- | --- |
| L68 / 126 | 当前197同代目标到[189,125]，HP64 |
| L69 / 127–128 | `6eb38001bd7d0000000000`（11B），4:179 status1、HP0，死亡格[189,125]，received_ms2125693258.878458 |
| L70–72 / 129–131 | 普通掉落4370、5917、357；357原包 `700200650100000100bd7d`（11B），id2/kind0/count1，同死亡格，received_ms2125693265.1145 |
| L73–75 / 132,136,140 | B8 actor3（各50B），主人Lv11/12/13、free29/34/39、HP与maxHP47/50/53；随后SP事件135/139/143为6/7/8 |
| L76 / 144 | `b6031c25000000000000`（10B），主人经验9500 |
| L77 / 145 | `b6006170000000000000`（10B），active0经验28769 |
| L78 / 146 | `bed7170c00`（5B），绝对GP792535 |
| L79 / 147 | kind1/resource197/variant1地面核心，仅观察、未操作 |
| L80 / 149 | `7bb3100124001c00`（8B），source0:22→target4:179，flags1、damage36、extra28，received_ms2125693291.187208 |

以纯解析复解70/B6/B8/7B及68，读取6E派发规则交叉核对；不把extra28擅自改称第二伤害或经济字段。7B晚于死亡约32.309ms，晚于宠物B6约6.668ms；raw与SSE一致，不是SSE重排。只有一个7B与一个6E，源槽0属于当前主人22的active0；没有本次主人actor3攻击。357距死亡约6.236ms且同格，在既定两秒两格观察窗内，结合唯一请求、同代目标、唯一死亡和后到自有7B，可接受为本次自然掉落关联。70无owner或击杀者字段，不能宣称wire归属标签、拾取权或随机概率已证。

原断言位于 `tests/browser/test_pet_leaf_collection_live.py:186`，硬要求 `hit.id < death.id < first_growth.id`；实际为149 > 128 < 145。`first_asset_failure.state`已含这条7B（last_event_id159），不是简单漏等包；需要由root修正有界完整事件关联，不能只删除成长/资产门禁。原failed不改写成passed。

## 完整资产核对

逐字段比较 entry226、before_attack_0、first_asset_failure及before_owned_cleanup，前两者资产严格一致；失败现场与cleanup资产也严格一致。全状态除world、latest、时间/事件标识、metrics、packet_counts外无顶层变化。world的业务差异全部为所列成长、战斗/掉落/实体运动及派生revision。

六条67（L4–9）各121B，去opcode后完整120B的SHA均等于各row及origin.raw_hash，关闭前完整record/origin均未变，无字节豁免。五个口袋宠物全部字段严格相等；active0只变 `experience:23569→28769`、`projection_revision:0→1`、`provenance:packet→experience`，等级16、HP122、stats、装备/时效、variant、generation1、origin/raw/hash等全部保持。owner_pets SSE id51–56/145 的全量revision连续1…7，sequence为4…9/90；received_ms逐条匹配67/B6原包，最终全量pets严格等于cleanup。无宠物B8实样，不能称宠物升级已实测。

L10原68完整解析严格等于前后inventory：12个占用槽全部item/count/option/option_level/duration/synergy/synergy_level相同，equipment仍空；没有357进入背包。任务仍1=2/2=1；技能仍skill1/lv1/allocated_sp4。canonical SHA：inventory `8f0249019f3b5406157d34f5381b989d4ad3cedf3892e66f59b04350712d1ad0`；skills `0d264fbb298437cfe839ddddbb2330e3dd50bccf5ee984d6c5a5584474586ad3`；quests `45db2c44c7765a4f17685e46e12e23ef75a3de2654a2f22604a31a8aaf1e11a3`。

主人差异仅原B8/B6/BE覆盖的level/free/经验阈值与当前XP/HP及对应stats[10,12]/GP：Lv10→13、free24→39、HP44→53、GP282476→792535；其它stats（含MP15）、身份/外观/guild/effects/budget均不变。SP5→8由SSE id59/135/139/143、46总计4次和源码46解析支持，缺原46body，不能标成逐包字节复核；BA三次仅计数，不据此推断未解析效果。该结论限会话已公开完整资产，不含未加载仓库、其他角色存档或SQL持久化。

## 关闭与交付限制

`close_identity={attempt:226,public:226,zones:1,retry:0}`；唯一logout200后报告terminal与独立offline文件除bridge_ms外完全一致：offline227/retry0、ready/connected=false、world=null、latest=[]、pending=null，last_event_id178；transport.last_close为epoch226/complete=true/roles=[login,manager,zone]，zone_connections0、无handoffs。支持本次owned正常cleanup完成；原 `normal_close_verified=false` 是未走到计划路径验收，仍原样保留，不把当前offline当作角色重登保存证明。

未拾取（pickups空）、未召回（pet_recalled=false）、未恢复、未任务提交、未SQL验证；自然357仍是离线前场景观察，不保证下次会话保留或可拾取。root后续应在完整可玩闭环中处理成长顺序和恢复接续；无须为本次已证动作重跑准备或重做低风险研究。本有限复核完成即停止，代码修复、集成及里程碑清理由root统一执行。
