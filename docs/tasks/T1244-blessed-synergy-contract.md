# T1244 · 1027固定升阶与9003头盔共享合同

目标是新增正常玩家操作：普通1027对背包中的普通9003执行原固定升一级，并让正常装备界面支持9003槽2的穿脱。复用既有C3/00、C4 kind2→源85→目标85模型、共享经济锁、UUID/完整源与目标/写前门及正常页面。保留普通1018→9004的全部既有能力、随机0/2结果和实际证据。没有自动脱穿或成功后连点，也不为资格降低已25阶9004。

## 已核依据与未知

T1233原代码：1027 restrict326的bit6给UpSynergyLv正参数10000，该路径eax=1并跳过GetRandom；目标共鸣1..24成功+1，0拒5、25+拒6，仍由C4/源85/目标85完整三证确认。原非原子失败、重复/乱序/未知仍不可补ACK。1027名称含祝福或共鸣不能推断宠物API。

T1240原9003为驱逐舰头盔：type1/maxCnt0/require140，equip_type14，候选[2,0,0]、阻挡[2,0]，require_type/value0、duration/type0、restrict2、ech6三项0；type0 mask201318434 bit14允许。EquipmentIntent原本支持槽1..10，现wear_raw固定6只是旧有限驱动限制，不能据此改原协议。

T1243已经真实一次固定3×52 SELECT核同1027完整49字段+两个计数、9003 provider18字段+唯一计数、type0 mask+唯一计数；报告SHA **052a7984fb58375dd20148206d0048216d12f642de4b3e5b6afd2425c9658e65**，592源/证据保持、console正常退出、offline816保持并released。见evidence/t1243-current-configuration01。该报告仅当前配置，不是新施用。

815候选：1027袋13×87、唯一9003已穿装备2/count1/option8/10/duration0/synergy194/24；9004已25。全部业务仍需future fresh，不把历史槽/数量作指令。当前未脱9003、未消耗1027，没有新游戏会话。

## 固定公开接口与兼容

1. 保持 `/api/inventory/synergy-upgrade` 六字段 `{epoch,request_id,material_slot,expected_material,target_slot,expected_target}`，不增加客户端权限或任意profile参数。profile由已验证材料ID和服务器内部配置决定。
2. 现 `synergy_capability()`无参数结果逐字段保持普通1018旧对象。扩为 `synergy_capability(material_item=1018)`：支持1018、1027，未知或非真整数返回None。新增 `synergy_capabilities()` 返回 `{profiles:[旧1018对象,新1027对象]}`；root在state另加 `synergy_upgrade_capabilities`，旧单项 `synergy_upgrade_capability`原样保留。
3. 新对象固定 `{profile_id:'blessed-synergy-upgrade-1027-v1',material_item:1027,target_items:[9003],quantity:1,min_level:1,max_level:24,random:false}`。本批只开1018→9004、1027→9003，不开放交叉组合或其它目标/材料。
4. `synergy_material(record,slot,material_item=1018)`、`synergy_target(record,slot,material_item=1018)`保留旧默认调用。1027为count1..999且所有aux/duration0；9003单件/duration0/共鸣1..24、完整8字段真整数，并核内部可信9003 provider。模型构造器签名不变，从material.item选择profile；public旧shape保持，新收据profile_id为新对象的id。完整pocket冻结、历史、result/window/原非原子保护不变。
5. 新1027 code0才可生成目标+1；code5/6仍明确rejected且不消费；任何code2是与原固定规则矛盾的conflict，保存首次实际result、expected_after.target保持None且不能被后续85补成confirmed。普通1018 code2行为不变。未决历史不得因为profile切换被释放或当成新成功。
6. 9003普通provider绑定本次T1243实际证据的新configuration_profile；三个旧provider对象/tag保持。hero type0 mask值不变，来源新核同另记录。EquipmentSession ITEMS仅追加9003；不改既有实际slots/block/等级/mask/原88/89/85/BC/8A/B语义，不设计自动交换。

## 正常页面

沿 `web/synergy-upgrade-ui.js` 现DOM及按钮。优先核新profiles列表（每个固定对象严格验证，重复/未知/类型污染不得扩大许可）；无多项能力时兼容原单1018能力。材料选择明确绑定其profile，只列该profile允许的当前背包目标，切材料要废弃不兼容目标/预览。确认前再核profile仍在当前能力集合、当前完整source/target、epoch/stream/world/entry/owner与共享门；能力移除/变更、迟到HTTP/SSE不能确认旧意图。

1027预览明确原规则固定升一级、单件消费及服务器确认边界，不显示随机降阶风险；1018原预览和结果保持。1027矛盾code2显示冲突/待同步，不能显示已降阶成功。两类真实public收据/历史各按对应profile严格核；normal cancel零POST、未知不重发。现bag提示须按实际结果，不用假伤害、假动画或模拟冒充服务端支持。

## 文件归属与子交付

共同基线为root提交此合同和配置证据后的HEAD。子agent仅离线、无浏览器/网络/SQL/凭据/实服/服务/共享缓存权限，不修改公共文档矩阵或其它任务树。独占var保留原失败与source SHA。

- T1245后端：gateway/synergy_upgrade.py、gateway/equipment_profiles.py、gateway/equipment_session.py中的ITEMS及必要直接相关窄test、docs/tasks/T1245-blessed-synergy-model.md、var/t1245。不得修改Standalone或synergy_upgrade_session公共接线。证明旧1018实际public逐字段保持、新1027 code0完整三证/5/6/矛盾2/partial/new68/交叉目标拒，以及9003可信配置/槽2装备能力。产真实模型public JSON有限fixture供UI/root（标明synthetic）；单提交待验收。
- T1246界面：现web/synergy-upgrade-ui.js、tests/js/test_synergy_upgrade_ui.js及必要独立离线fixture、docs/tasks/T1246-blessed-synergy-ui.md、var/t1246。不得改world-player/HTML/HUD/API/共享缓存。沿现Node精确平台no-sparkplug命令，老17组与真实模型public兼容；材料切换/能力撤销、profile串线/迟到/冲突2/取消/恢复历史有意义检查。作者可先本地fixture，最后必须核T1245真实模型public；单提交待root验收。
- root：公共session/Standalone多能力接线、页面/HUD必要接线、集成/正常Chrome/验收和所有实服。后续实际有限驱动只扩现组合参数与原raw守卫；不复制新登录/导航/transport/全套driver。实际流程合同另冻结后执行，不能把本合同当实服前像。

正常交付继续要求可操作入口→服务器权威结果→相关拒绝/取消/异常→必要恢复/持久化→原证。当前配置不是实服结果；原1018已消费94→93与9004 24→25不再重放。活动宠HP/MP回退、共鸣收益/Windows/其它兼容欠项保持。
