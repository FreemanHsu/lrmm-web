# T263 — 奖励证据独立只读审查（待 root 验收）

2026-12-07。分派基线为 root 声明的 `23bc840`。本任务只新增本文；不修改源码、原始证据、总进度，不提交。没有联网、执行 SQL、访问 console、检查运行进程、读取运行 journal 或秘密。审查只使用指定三份既有报告、纯模型/driver源码和 T254/T255/T256/T260/T261/T262 记录；Python 仅用于本地 JSON、SHA、字段与 schema 对比，没有执行实服 harness/driver。

结论：在以下归档范围内，未发现首次奖励、被动重登和最终 selected-fields observation 相互矛盾的确定问题。支持“唯一已记录奖励意图后的可见奖励目标符合、一次新重登保持一致、最终五表选中字段观察符合”。不支持把 T248 原失败改成通过，也不支持完整奖励 ACK、全量持久化、崩溃耐久性或实际复活验证。短期任务已交付，最终验收由 root 作出。

## 检查一：证据固定与历史边界

独立按文件字节复算 SHA256：

|文件|SHA256|
|---|---|
|`docs/evidence/t248-starter-reward-live-01/report.json`|`f372110ffba8e92a63dc615fe1b59e5f2952ad4ddf840ea491050dd0c23cef38`|
|`docs/evidence/t251-starter-reward-observe-01/report.json`|`0dd81328da7160d412dc816460de853f8815ee6178b27d210eb6f4524379577f`|
|`var/t250-starter-reward-save-04.json`|`5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e`|

T251 的 prior-report SHA、T250 的 reward/observation SHA 均对应上述实际文件。三报告的 source 起止映射相等；T250 中 model/driver 的文件 SHA 与本次读取的当前字节一致。没有改写任何报告。

T248 为 `failed`，`failed_stage=logout`，错误为 `Matching complete owned close required`，cleanup 为 `Owned epoch/retry changed`；`closes=[]`、`ended_offline=false`。其记录不足以单独证明完整正常关闭。T251 独立提供先前 close attestation 和新观察闭环，不追改 T248 历史状态。T250-01/-02/-03 的失败及历史 T193/T200 保存只作任务背景，均不计为此次存档通过；本次未独立读取这些历史原报告。T260/T261 中 13 查询、T262 中 9 查询分别属于各版本，不把历史文字套到最终报告。

## 检查二：唯一请求序列与连接 epoch

逐条查看 requests/responses：T248 恰好五个 POST，均 cycle=0，依次 `/api/login`、`/api/characters/select`、`/api/npc/open`、`/api/npc/starter-reward`、`/api/logout`，stage 对应 login/select/open/submit/logout；均响应 200。T251 恰好三个 POST，依次 login/select/logout，均响应 200。两报告其余只有 config/events/state GET，包含实际 events GET/200，`errors=[]`，没有 cleanup 请求或额外物品动作。这里的唯一性是这两份完整记录及 root 独占声明范围内的唯一；归档不是独立的全服务器请求审计。

|节点|公开 epoch / close|依据|
|---|---|---|
|首次连接与初始地图130|2|T248 initial_public、reward_intent、selection step|
|目的地图057|3|T248 destination_public / destination receipt|
|第一次退出后|offline4；close2，login/manager/zone/zone|T251 offline_before + prior_close_attestation；不是 T248 自身成功结果|
|唯一被动重登|5|T251 selection、当前公开值、新 reentry snapshot|
|最终退出|offline6；close5，login/manager/zone|T251 normally_closed、closes；T250 20份 offline samples 一致|

close 归属于连接 epoch；跨地图后 public epoch3 不应要求 close3。T250 的20个采样均 offline6、retry0、connected=false、ready=false、同一个完整 close5。报告称9条查询均已派发、无重试且 console 正常退出；该部分是工具归档的观察，本文未访问运行状态。

## 检查三：永久 intent 与后态来源

同一 request_id 为 `b3162d4e-a9ee-4fa7-85f2-18b4a65e124f`，profile 为 `starter383-first-grant-v1`；原 intent epoch2、npc_key `5:0`、resource383、revision1、baseline digest `667fb590183795e9f159d8627323fb1b7717374101512477f47a167def5a1099`。T248 与 T251 intent 精确相同。

T248 本次初始公开值是 map130、nickname0、gold0、背包/装备/宠物/技能/任务空、skill_points0；不是借用历史空前态。T251 初始及结束 operation 的 baseline、delivery、manifest、request、sealed source、persistence 逐值相同，原 destination_entry 逐值未改变；初始 reentry=null，结束为新 epoch5 的 visible_targets_match。原 destination epoch3、entry_generation5；新 reentry entry_generation10。新 snapshot 七个屏障均标明 epoch5/generation10、complete/current=true，`current_barriers_inferred=false`。

delivery 始终 `may_have_sent`，不能翻译成服务器奖励 ACK。永久 tombstone 始终为同一 request_id；metadata revision27→30、epoch_high_water4→6，operation revision26→29。source 为 sealed/entry_changed。这些公开提取记录支持原操作禁止重复和新重登增量，不证明另一任意部署也永久去重。

prior journal SHA `a11e01a71c3718a211d4a486fec6dc6c72810fda1f4bc4cb1b92c6a603b650ef` 与 final `aa16a99c551f1dcf71107a600a1adfd3009a474215464029a0ebb444fff070b6` 在 T251/T250 间一致。本文没有打开原 journal，不能把提取 JSON 重组后当成原文件字节或称其 SHA 已独立复算。manifest 为 configuration_derived / external_loader_responsibility；不能把配置推导等同于实服25次脚本调用全部完成。

## 检查四：实际六宠与库存

T248 destination_public 与 T251 current_public 的完整 inventory、pets 对象均逐值相等。六宠实际资源顺序为 `[208,208,208,341,327,278]`，storage1、slot0–5、variant1；公开 origin record 的六个 SHA 均独立从其 record_hex 复算相符。实际随机属性取自这些公开记录及归档 DB 行，未用配置生成或补造。

|slot|resource|实际level|sex|HP|MP|growthtype（record90/DB）|
|---|---:|---:|---:|---:|---:|---:|
|0|208|16|1|136|37|5|
|1|208|16|1|121|35|5|
|2|208|16|1|126|35|2|
|3|341|38|0|689|65|3|
|4|327|38|1|717|66|1|
|5|278|35|1|514|62|2|

对六条 stored pet 行独立按公开地址核对 resource、sex、variant/state、level/baselevel、原记录 mixnum/exp/growthtype/enchant_grade、HP/MP、装备槽及三件装备 item_idx，全部一致。六个 DB serial 是非零唯一十进制字符串 `7716366045677772801` 至 `7716366045677772806`。地址对应不构成 wire 永久 serial 身份证明；未宣称 DB 宠名、str/dex/aim/luck/race_val/max_baselevel 的公开字段映射已验证，这些仍在模型 unknown 中。表内 level 是此次实际值，不证明随机分布或所有配置参数最终语义。

|背包slot|item|count|duration原值|
|---|---:|---:|---:|
|0|8326|1|10800|
|1|8593|99|0|
|2|8115|10|0|
|3/4/5/6|5904/5905/5906/5907|各1|0|
|7/8|5908|各1|0|
|9/10|5909|各1|0|
|11|5910|1|0|

以上12个公开地址与存档 socket_type0/socket_num 逐槽一致，item/count/option/option_level/duration/synergy/synergy_level 均离线逐值一致；装备为空。5908与5909各是两槽各1，不误报单槽2；8423没有出现。8593、8115 DB serial为`0`，符合模型允许堆叠物品serial0的规则，不能套用宠物非零唯一规则。

8326 的10800同时在目的公开、重登公开、DB selected field出现。T250内归档 T252 静态规则为180分钟×60秒，只适用于 untouched pocket/type1 路径；八POST的无物品动作及 inventory不变提供该限定的证据。静态规则自身是 archive-only，未执行游戏；不能由它证明别的物品或宠物 duration 单位。其余物品0以及宠物 raw2964576978虽有相同原值，仍不解释为到期时间、永久或倒计时，也未验证装备/使用后的时效。

## 检查五：DB owner、serial、选中字段、counts、schema

T250-04 为 `selected_fields_observed`、`selected_fields_match=true`、`inspection_complete=true`、`persistence=partial_field_observation`。检查依据为其 `comparison.stored` 的实际归档值，并未只依据 success 标签背书。

五表为 u_hero/u_item/u_hench_1/u_hero_quest/u_HeroSkill。counts_before=counts_after，分别1/12/6/0/0，与归档行数完全相等。非空表所有行 id_idx=hero_order=1；hero serial为字符串 `7716319698333339649`、hero_type0。hero的 map57、cell(93,111)、nickname1、gold0、skill_point0对应当前公开值；quests/skills均为空。计数未变只能排除这两时点的数量变化，不证明各行在全部查询期间原子稳定。

metadata 有65个指定字段（12/12/32/4/5）；逐表检查字段集合、内部表名、重复列/ordinal及已存数值的类型范围，均符合当前纯模型。name是hero额外schema字段；u_item duration/synergy/synergy_level、pet enchant_grade/duration等允许nullable，不能把nullable误报为实际读到NULL。64位serial/exp保持十进制字符串，无浮点近似。九个 query_sha256 与 T262 的固定九条表格逐个一致。报告 snapshot digest 与 comparison digest 一致为 `0b3f17f871692efb02680b699130650b6999b1fa134df2f3de629be8a3978dce`；本文只核对该引用一致，没有自行重算规范化snapshot digest。

有一个明确的可复核边界：报告保留的是 normalized stored 和拆分后的metadata，未保留原始数值SQL行、table-metadata原行、hero `BINARY name` 判等位。源码 `validate_rows` 确实要求hero名称判等位=1，成功路径才生成stored，但该位归一化后被丢弃。因此本文只能说明driver路径检查过它，不能宣称独立亲验数据库姓名字节，也不能从stored补造marker/name位后声称完整重放了原始SQL验证。拆分schema可审，原传输tag/原结果集合则只能依赖成功路径归档，不能独立重放。原始SQL输出未保存不是本次发现的字段差异。

## 检查六：revive57与来源提交

`comparison.stored.u_hero[0].revive_zone_idx=57` 是本次归档的选中数据库字段，且模型明确对照目标57。它支持“读取时该角色存档复活区域字段为57”；它不证明人物经历死亡、实际复活目的地/坐标、运行内存已加载该值、layer254确认、重启/崩溃后仍耐久，也不补足25调用奖励ACK。T248/T251可见回执仍把revive列为unknown，与新增数据库字段观察不矛盾。

三个来源须分开：

|用途|报告中的提交|
|---|---|
|原首次奖励/T248；root声明已加载网关|`3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a`|
|T251观察工具|`ade53071c847508c14a75339bac6ad1a17cf616b`|
|最终T250 driver冻结来源|`23bc840338ada798ab9eb886790afa51ad2ddc42`|

T251/T250的60项 loaded_gateway_sha256 映射彼此相等且与T250 source map逐项相符；报告明确 provenance 为 `root_attestation_and_local_git_byte_comparison_not_process_self_proof`。本文只核对归档映射与当前model/driver字节，没有检查进程或独立重做全部Git来源证明；不能说网关加载了23bc840，也不能把loaded attestation当进程自证。

最终九次分别SELECT，不是事务快照或保存队列屏障；即使20次offline采样、counts相同、选中字段相等，也仍不覆盖未查询字段、保存队列原子性、崩溃恢复或长期存档。root可据此验收限定证据闭环；若结论扩为上述未证项目，应另立授权与证据，不补写历史成功。

## root验收
root已阅读全部结论并核对T250-04归档SHA及当前状态记录，接受上述有限独立复核；未将缺失原SQL行/姓名判等位/运行进程证据冒充独立验证。T254限定闭环已归档；完整F07仍部分支持。
