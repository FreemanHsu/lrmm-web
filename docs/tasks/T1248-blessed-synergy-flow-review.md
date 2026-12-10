# T1248 · 1027/9003正常流程有限扩展审查

基线 `2200a64dae53d4386cdc3de01eeb596c412b469c`。只读T1244、T1224、T1227原failed与独立root审计、T1236修复及当前flow/helper/unit；只写本文和var/t1248，不提交、不改实现、不执行网络/SQL/浏览器/实服。结论绑定var/t1248/sha256.json所列源，不替代未来实现验收或root独占实际合同。

**可以复用现三操作流程，无需第二套driver；不能只替换材料ID。** 必需变化是封闭的材料/目标/装备槽/profile选择贯穿全部原包和资产证明，加上1027固定结果/预览语义。T1236恢复链无需因槽2新增自然包豁免。产品T1244正在独立实现，本审查不修改它或提前宣称1027模型已集成。

## 最小内部参数与精确改点

建议仅给现入口及四个helper末尾增加keyword-only `material_item=1018`，旧位置调用和默认对象保持。内部真int白名单只接受1018/1027，解析成固定tuple：1018→9004/6/原profile/random=True；1027→9003/2/blessed-synergy-upgrade-1027-v1/random=False。不能独立接受任意target、slot、profile_id或HTTP权限，不从背包“哪个存在”自动选下一材料。接口最终由root合同冻结，本审查不改签名。

|位置（本基线行号）|必要最小变化|
|---|---|
|`synergy_upgrade_assets.py:39,55–60`|CAP和_state按所选固定tuple核；1018继续旧单项能力逐字段相等，1027严格核新profiles对象存在且完整可信，不能把旧单项1018当1027能力。新列表缺项/重复/未知/类型污染不扩大许可。9003准确槽2cap；每个state/receipt.before/after都复核同一选择。|
|同文件80–98|synergy_selection按显式材料动态唯一定位源、对应唯一已穿目标与动态首空；synergy_material/target传相同material_item，返回实际equipment_slot。_interval必须将选择传给两次_state。源/目标全部8字段、count/duration/level、无第二同目标不降级。|
|同文件127–164|unequip/equip全部固定9004/6位置替换成同一内部tuple：查找/空槽判断/body/EquipmentIntent/调用wear_raw。穿回取已证当前后像1..25，不能再套升级前1..24而误拒25。动态袋槽不固定21。|
|`test_equipment_enchant_live.py:694,703,738`|wear_raw可最小新增keyword-only equipment_slot=6；严格真int普通槽范围，worn.slot及自己的8A/B.slot比较使用参数。旧调用不变；新helper只传固定2。不能直接删slot检查或复制一份wear_raw。|
|`synergy_upgrade_assets.py:167–194`|按所选材料/目标/空装备槽重建完整六字段body；真实SynergyUpgrade仍自行按material.item确定profile；完整public必须与当前after吻合并核所选profile。1027只有code0 confirmed或clean5/6 rejected能返回可续证据；code2必须conflict/停止，不落入194行的通用else=downgraded。|
|同文件277–297|selection、_state、逐笔proof均传同一固定选择，不能某层默认回1018。三个严格receipt记录形状不变，不用给原receipt追加权限字段。_normalize只归一刚证明的实际变化，保持原前像窗口保护。|
|`test_equipment_enchant_live.py:1886–1906,1954,1965`|SynergyFlow构造时冻结所选tuple，所有helper调用显式一致；新run参数只供root离线选mode。新增report的选择元数据如需可仅新mode记录，旧1018报告/回调键保持；根封装必须知道所选模式。|
|同文件1990–2023|当前cap查找、selection、equip目标空槽、body equipment_slot以及proof调用共同改成固定tuple；穿回来源仍是第二笔已证receipt.expected_after.target，不用初始24阶拼后像。|
|同文件2040–2045|预览分支：1018继续要求升/降；1027核单件、固定升一级/服务器确认文本，不强制“降”字。不要仅删除全部预览断言。具体文本与最终T1246页面对齐。|
|同文件2052–2063,2100–2104|首次实际result与终态public按profile核；新mode不能由code2导出downgraded，finish也显式保护。不能只靠UI状态字符串或宽泛else。正常报告outcome仅upgraded或rejected_restored。|
|EXTRA：helper17–38、driver1874–1880|追加T1244/T1243真实配置、新实现任务/必要test与实际依赖；保留旧1018源码/合同/证据。新的source闭包不能改写T1227原578源归档。|

不需要改变HTTP六字段、C3/00或C4kind2、EquipmentIntent范围、API路径、业务opcode、请求UUID、关闭/auth栈。`SYNERGY_PATHS`四项、budget/claim（driver1912–1930）、root callback阶段及每笔先封存再回调（1977–1988）可原样复用。fresh600秒/零移动/零采购/零技能/八口袋无活动宠仍按未来有限合同冻结。

## 原包和结果守卫

脱下仍需原85(mode1，精确动态首空+完整9003记录)→唯一33字节BC03→自己8B(slot2,reason0)；穿回原85(mode0，精确来源清空)→唯一BC03→自己8A(slot2,完整实际后像)。helper151–162额外限精确三包顺序、数量、owner actor及完整库存重放，不能仅依赖wear_raw宽容远端包。8A/B的appearance和BC14stats按原包读取，不把头盔属性或外观猜成项链数值。同值BC仍是证据；不去重。未证额外宠物/效果变化继续停止独审，不能为换头盔扩大白名单。

升级原C4的kind仍2；result字段2与kind2不同。1027成功只有C4 result0→源85恰减1（最后1件可清槽）→目标85仅共鸣+1，完整pocket连续。5/6必须唯一C4、零两袋85、全部资产仍前像、真实rejected/current UUID，才能进入既定clean拒绝归位。code2即使随后两85看似吻合，也不能confirmed、生成可穿回expected_after.target或称合法降阶；首次result保存、conflict锁存。模型未完成/交叉材料目标/profile串线/缺源扣减/新68补ACK/错序/重复均停止。

每笔完整body/UUID/expected_item及packet_counts仍由现proof核；原raw ordinal只是局部重放序号，不冒充真实write floor。root仍须独立核实际SSE/current receipt、POST匹配、arm/dispatch前像和original rows截止时界。出站88/89/C3不一定有原字节捕获，只有guarded POST+send计数时如实陈述，不伪造原出站包。

## fresh、恢复及清理边界

815的9003槽2/24阶和1027袋13×87仅历史候选；本批T1243已经配置核同，不能把它当future fresh。root旧wrapper还固定T1215/810 predecessor、1018配置与装备6（归档t1227_root_runner.py:21–22,47,160–173）。新wrapper必须用此次实际已验最后关闭/所选保存及对应全资产历史重新绑定，不能原样启动旧wrapper。此为未来root封装清单，不新增查询/登录或复制驱动。

整个流程只用同一fresh唯一源及完整目标前像，预览/取消之后的root arm/dispatch再次核；选中的普通1027唯一性不因仍持有1018而误拒，旧1018/已25阶9004都作为非目标完整保护。收据记录的顺序/原代次/时间、初始到所有中间前写窗口、八宠120B/raw/decoded、九timer、GP/完整库存/quests/44/XP/SP、owner位置/预算/空effects/free_points均保持helper现有边界，不增“头盔例外”。

正常穿回只在完整code0成功或上述clean5/6之后；部分/未知/conflict/code2/自动恢复/根回调拒绝时不继续88、不再次C3、不主动completed resync。root已有cleanup只做所属认证恢复与正常退出；若装备仍在袋中，后续仅恢复目的穿回须另核fresh/结果并冻结独立动作，不自动猜测归位。claim在派发前占用且不返还，root开始cancel/logout后绝不业务。硬刷新零POST且两种收据保持；只有三笔齐全允许一次completed resync。

T1236 `_owner_segment`216–258必须保留：从previous真实cutoff重放旧代自然BD尾段→唯一新66完整14stats/hp/max/free/budget/appearance严格同值→新66之后BD03 index10/11单调有界重放至当前完整player。新66已经回退不能靠后续BD补平；旧代包晚于新66、66前BD、BC/BE/45或其它未证经济包继续拒绝。跨entry新entity由原66绑定，known_absent仅历史；同entry不放松。恢复两history规则（255–257和driver2086–2089）及重置64/69计数不变。

原T1227 report status=failed保留；root独立状态root_synergy_upgrade_verified绑定578源/67原包与原报告SHA。实际813主人HP39543→脱下37609，穿回max恢复但current未立即补满；旧813尾BD37741→新815原66同值→BD37807、最后快照后BD37873另由关闭尾证据接受。新9003不预期同样数值，也不复制旧实际BC作为新fixture来源证明；不制造before_close，不因自然回复关闭vital/活动宠债务。

## 有限验证建议和本次证据

本次离线probe `python3 -B var/t1248/probe.py` 首轮四项通过：真实旧1018模型+helper code2仍confirmed降阶；真实EquipmentIntent接受合成slot2的85/BC/8B；当前wear_raw对相同slot2原样拒绝（明确待扩点）；归档原failed与独立root审计SHA绑定一致。没有生成伪1027成功模型，没有跑全套、UI/browser或实际服务。probe源/JSON/日志均保留，原失败不存在则不捏造。

未来最小验收保留旧默认资产/driver21项及T1236反例；追加少量真新模型链：1027 code0→25和clean5/6归位，slot2错自己6/远端actor/源完整字段或UUID错拒，code2即使后续85也停在两次POST且无穿回/重试/resync，能力撤销/交叉1018→9003拒，动态源与首空、取消/刷新零写，新旧BD与66回退保护。mock仅页面/OwnedSession运输/根边界；资产、真实模型、entry与原包proof不mock。旧1018code2及原实际已封存JSON应保持原意义，不能把新默认换成1027后更新旧expected掩盖兼容回归。完成后由root决定实现批次；本审查不自行派任务。
