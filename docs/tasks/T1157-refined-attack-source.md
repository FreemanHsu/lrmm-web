# T1157 · 原876精炼攻击石的有限家族扩展核验

状态：原证核验完成，未实现876业务、未查询当前配置、未实际使用。共同基线 `c938a3b1`；只交付本任务文档及独占 `var/t1157/`。原875、311、319保持原范围；不研究8114制造材料，不重放已验成功。

## 结论与当前前件

876是原875同一普通附加属性协议的第二个固定分支材料，可有限增加为普通201／5910的来源。原配置、原机器码共同给出 **option=2、option_level=1、每次消耗1件、固定成功分支**；不是依据“精炼”名称或客户端描述推断成功。服务器仍能拒绝、静默或传输未决，必须取得真实三证才能确认。

历史实际 T1149 report `steps[10].state` 为epoch793：袋15完整普通876×10，五附加字段皆0；袋10为普通170×1；没有201／5910。170原表 `type=0`、`equip_part0/1=11/12`，不满足原强化目标 `type=1`、各非零装备部位≤10，明确排除。当前缺少可用目标：后续由root正常取得普通201或5910，再以fresh身份、完整来源和部署配置为准。历史袋位不是下一次操作授权。

## 可复现原件与完整字段

`var/t1157/read_source03.py` 只读原ELF／原客户端、既有反汇编、RawExt四个白名单静态表与item.sct，复用现有 `research_hp_item`、`research_ordinary_consumables.matching_rows`；没有网络、SQL、服务或凭据访问。四源SHA、四表SHA及SCT SHA全部先与旧证据常量精确核同。17段旧T790窗口逐段从原可执行文件提取bytes并核SHA，原assembly同时保留；不是只引用旧结论。

最终 `var/t1157/source-evidence03.json` SHA256：
`9e46a694145d36d3887c8a5b9e7590633692cf1ace17b574c9a1f997f53929a7`。
其结构：`sources` 四源路径／SHA，`tables` 四表SHA，`client_catalog_sha256`，`item_rows` 五行完整50字段／偏移／原hex／客户端SCT，`effect876` 完整六字段原行，`reused_t790_windows` 17段地址／bytes／SHA／assembly，`prior_evidence_sha256`。全49数值字段顺序与后续核对expected也存 `checks01.json.configuration_expected`，不只摘录几个有利字段。

| 原行 | s_item.MYD偏移 | 关键配置 |
| --- | ---: | --- |
|876 精炼的攻击石|111867|type4、equip_type1、maxCnt999、duration/type0、restrict326；ech_type0=3、ech_typenum0=1、ech_x0=1，其余ech三组全0|
|875 对照|111731|与876完整50字段仅idx/name/ech_x0不同；875值0，876值1|
|201 狩猎拳套|26262|type1、equip_type4、equip_part0=1、block_part0=1、require_level12、kind2、rank3、restrict0、duration/type0|
|5910 奇卡项链|337383|type1、equip_type23、equip_part0=6、block_part0=6、require_level5、kind0、rank0、restrict2、duration/type0|
|170 猎人-传送戒指|22363|type0、equip_type25、equip_parts11/12、block_parts11/12；拒绝作为目标|

876完整非零数值字段恰为 `idx876, price10000000, type4, maxCnt999, equip_type1, ech_type0=3, ech_typenum0=1, ech_x0=1, restrict_type326`；其余40数值字段皆0。完整name另列。原价格不是本次消耗GP，也不是当前报价。

`S_ItemEffectiveData.MYD@36304` 全行：`[876,"物品名字",3,1,1,"暂无"]`，hex `0338373608ceefc6b7c3fbd7d601330131013104d4ddcede`。与s_item嵌入效果3/1/1一致。客户端SCT确含攻击力+2／100%描述，仅保留为原文旁证；本交付只核option2/level1编码，不宣称当前角色攻击数值增加2、穿戴效果或保存成功。

## 原始入口、目标与结果

- 客户端 `0048400f..004840ed`、`00487533..004876ae`：普通type4／equip_type1材料进入目标选择并构造 **`c3 00 target_slot material_slot`**。两个背包槽0..79且不同；不能颠倒源目标，不增加数量或任选效果参数。
- 服务器C3分派 `08088aec..08088b03` → `HZC_Request_Enchant@080dd300` → `UseItemToItemPocket@080bc6c0` → `EnchantItem@080a8680`。复用现有鉴权与经济写路径，不新造发送器。
- `080a86bd..080a8706` 要求目标type1且每个非零equip_part≤10；201／5910满足，170两项不满足。此处不是角色可穿戴规则，201可强化不意味着当前type0角色可穿戴。
- `080a8a18..080a8a52` 取材料 `GetEchData(3,1)`，要求目标option_level0，否则原 `c4 00 00` 拒绝。产品范围继续收紧为普通目标count1、option/level/duration/synergy/level全0，不扩大到任意异常历史装备。
- `IsRestrict@08064330..08064347` 读取restrict并移位6取bit；`326 & 64 != 0`，因此 `080a8a6a` 不进入 `080a8b88` 的GetRandom分支。`080a8a9f`写level1，`080a8aa3..080a8aa9`按实际effect值1计算 `1<<1=2` 写option。这里的2是位掩码，不是“随机result2”，也不是option_level2。
- 正常输出 `080a885b..080a8900` 为 **材料85 → `c4 01 00 target` → 目标85**。`RemoveMyPocketItem@080a7240` 扣1：count>1留同槽减1、count1清槽。目标仅option0→2、level0→1，其他八字段保持；GP不因这一强化动作改变。
- `record12@0809f6a0`／`85@0809f940` 仍为item:u16,count:u16,option:u8,option_level:u8,duration:u32,synergy:u8,synergy_level:u8，little-endian。C4本身不携带物品ID或事务ID，不能用它替代两个完整85或用RX猜一次TX。

原源／目标有效性、地图限制和人物内部状态仍能阻止请求；部分前置拒绝没有C4，地图限制可仅系统消息。没有资产变化的明确C4拒绝可rejected；部分变化再拒绝、错误槽／错误值为conflict；缺证／未知结果／full68／断线仅unconfirmed或既有保守诊断，不重发。固定分支不能借用311／319的result2/3/4当876成功。已确认终态与旧epoch／entry迟响应隔离继续沿现合同。

## 当前代码的必要差距与最小实施分工

建议新固定能力（待root冻结而非本任务启用）：
`{profile_id:'refined-attack-stone-876-v1',material_item:876,target_items:[201,5910],quantity:1,option:2,option_level:1,random:false}`。

1. `gateway/enchant_profiles.py`：现仅875／311／319；能力列表、普通source和material-aware目标校验需显式加入876，保持其他材料原目标／等级。不要放宽170或其它精炼石。现 `EquipmentEnchant` 构造期已取 `_profile.option/option_level`，固定／随机分支也由profile区分，可复用；新增876真实public与三证／拒绝／缺证／full68／终态冻结窄测试即可，不复制模型。
2. `gateway/equipment_enchant_session.py` 原 `/api/inventory/enchant` 六字段请求、inventory共享锁、request去重、写前两完整源／owner/world/client/zone/epoch/entry与RX floor、先85投影再观察继续复用。公共能力发布由root接线，不能给新材料绕过既有锁。无新端点或协议。
3. `web/equipment-enchant-ui.js` 不只是加一行profile：source白名单、普通目标material白名单、`getProfile`仅接受2或3项有序profiles必须补兼容第四项；`validOperation` 的 **`random=op.material.item!==875`** 和 **`success.option=1`** 必须改为所选已严格核验profile，不能误判876为随机或命中石。预览硬编码“属性1／等级1”也须使用准确profile；旧875顶层能力回退与311／319历史收据不能受损。正常预览／取消零POST、SSE优先迟HTTP、旧流历史与共享busy保持。
4. 复用实际 `tests/browser/test_equipment_enchant_live.py` 的 `Flow`／原三证与资产检查及 `test_equipment_enchant_offline.py` 正常页框架；旧 `Flow.run` 固定购买875，必须另加显式876有限模式，不能直接重跑旧main；本任务不建新driver。新能力纯模型public→真实UI跨层验证、正常页确认一次及刷新零重放后，再由root授权一次实服。实际验收需材料减1、C4目标槽、目标option2/level1及其他完整资产／计时器，完成后恢复／正常退出；恢复新68只证当前资产，不补旧请求ACK，所选保存要另有证据。

## 当前配置核对最小工具

实际工具名为 `tools/check_enchant_configuration.py`，原875／201／5910固定一次 `run_fixed_query`：49个s_item数值字段（不含name）+ item唯一计数／effect唯一计数／effect type／subtype／value，共54列、三行。按identity归并，避免数据库idx文本排序导致假失败。

最小受控复用是root另定固定selected集合201／876／5910、所有effect子查询限定876、期望末五列 `[1,1,3,1,1]`，保持 `COALESCE(...,-1)`、唯一行／缺行／NULL／真int／全部字段精确比较、LIMIT4、正常console logout、源SHA闭包和fresh输出。不要调用任意SQL接口，不覆盖原875证据或用旧查询成功替代876。新expected已纯离线列于checks01.json，不运行工具、不读取setup-doc。若核得当前配置不同则停止，不依中文名或旧静态证明强行启用。原bit6固定分支不消费概率表，此范围不需要泛查其它材料或随机率；当前部署代码和加载状态仍由root独立核。

## 本轮验证、失败与边界

- `read_source.py`／source-evidence01为原876／201／5910提取成功件；保留不改。
- `read_source02.py` 初加170时原 `matching_rows` 得3个字节匹配，唯一性断言失败；`diagnose170.log`、`diagnose170-candidates.log` 保留。后两处为其它行字段内部命中，含空串／控制字节，不能视作真实完整50字段行。03先要求除name外49字段全部合法十进制整数，唯一完整行@22363，再与原SCT及全表SHA绑定；没有掩盖产品失败或改原表。
- `PYTHONDONTWRITEBYTECODE=1 python3 var/t1157/read_source03.py` 成功；四原源／四表／SCT及17窗口精确核同。
- `PYTHONDONTWRITEBYTECODE=1 python3 var/t1157/check_evidence.py`：13项通过，检查完整字段差异、效果一致性、bit6/option2、170排除、窗口bytes、现C3/C4 codec、当前876确实被能力拒绝、实际793完整来源与无目标、固定3×54期望。
- 历史实际报告SHA `b946f575ce59deb59a1cb1244f2cf207d2bc47fe03ce60511b00e47d4166282b`，来源主库 `var/t1149-actual01/report.json`；只摘录指定两物品，不复制凭据。该报告不是876使用证据。
- 无业务实现、配置查询、实服、SQL、HTTP、浏览器、共享缓存、服务或主库修改。完整源码／产物指纹另存 `var/t1157/sha256.json`。本轮只证明可实施的原876子集；新鲜目标取得、当前配置、UI／模型扩展、真实876三证／恢复／保存均留后续。
