# T1263 · 下一新增玩家操作：878精炼力量石

审查基线0dfcec96。推荐只扩 **普通878「精炼的力量石」→背包普通201/5910，原固定附加option8/level1**。原证、现有协议/模型、正常商店与目标取得能力均已有；这是现五profile之外的新材料/属性操作，不重演876/877/1018/1027。可立即进入有限产品合同和当前配置核对；**尚不能直接实服施用**，当前878部署值未核、角色尚未持有878/普通目标。本文没有执行网络/SQL/游戏或修改实现。

## 筛选范围与未推荐项

读取FEATURES完整A–I矩阵及当前双队列；102行原矩阵完整列保存matrix-index.json。矩阵“1027尚未实服”已落后于T1255实际，本次以原819后像及root任务事实为准，不重演。A/B/H/I的显示、连接、地图与通用维护不构成本次新物品玩法；G多人依赖第二账号，不重复询问；C/D活动宠操作保留生命回退债。

优先检查当前slot0持有物品：8115原type4复活已支持，不能变成type8合成材料（T1179）；8593、3704、876、1018、1027均已有实际操作。3709穿脱已验，4F占槽直接交换原证不支持（T1152）。3746不能因名字“强化云”当强化材料（T790明确提醒）；1332/4515现有记录/目录不等于完整使用机制，本轮不补猜、不展开新族研究。319成功/保留/销毁/清附加四分支已实现（T1153），欠真实随机样本不能包装新产品。8114材料合成缺普通取得（T1209），不列为已具备依赖的替代。手动移动/拆合、基础仓库/买卖已可操作，不把重复验证作为新增任务。因878已有完整链，本轮不再列低确定性候补。

## 878原证精确范围

复用已更正的T1182原源包，source-evidence.json SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1。原s_item行offset112139，名称及完整49数值/hex已留source-index.json；唯一effect行offset36360为(3,1,3)。除idx878/price10000000/type4/maxCnt999/equip_type1/ech_type0=3/ech_typenum0=1/ech_x0=3/restrict326外，其余40数值全0。原普通生成duration/type、make_synergy与其它aux均0。

原客户端0048400f..004840ed为材料入口，00487533..004876ae选择目标并发送 **C3 00 target_slot material_slot** 四字节。服务器08088aec→HZC_Request_Enchant@080dd300→UseItemToItemPocket@080bc6c0→EnchantItem@080a8680。目标原门080a86bd..080a8706要求type1/非零equip_part≤10；保留已有更窄201/5910普通单件、五aux0准入，不扩任意物品。080a8a18分支取GetEchData(3,1)，value3；080a8a4e要求旧level0。IsRestrict@08064330..08064347取bit6，restrict326含64，080a8a6a跳过080a8b88随机分支；080a8a9f写level1，080a8aa3..080a8aa9写1<<3=8。

080a8850..080a8910原顺序是 **材料85扣1/末件清槽→C4 01 00 target→目标85完整8/1**；RemoveMyPocketItem@080a7240..080a7331每次扣1。此C4 kind0不同于刚完成的共鸣kind2；option8不是result8，不能改codec范围。操作本身不扣GP。早退/静默/缺证/非原子结果按现模型保守处理；固定材料result2/3/4不能成功，不补ACK/自动重发。

17个已审原窗口bytes与SHA逐项复核通过；源码原路径和SHA、完整范围/bytes保存在source-index.json。没有重新全面反汇编、执行原二进制或推断力量收益。

## 普通取得与实际前件

原s_npc_sale表SHA21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc：878在offset7840/NPC57与11120/NPC77，kind2/buy_ratio50，原10B行分别ff3900026e0300003200、ff4d00026e0300003200。优先已可达057的NPC57，不新增NPC或远程购买。

T800实际report steps4/11两次NPC57目录均878 slot25/kind2/base5000000/tax100，已核归档generation-and-catalog.json；这只是历史目录，非878成交，更不是未来报价，动态npc键11不等于resource11。普通9D/85+BE与MakeNew零字段生成由T798原六窗口及现产品复用。

819历史GP4164079835、21袋槽、八口袋/noactive；没有878或普通201。原201槽19 option2/1、槽20 option4/1都必须完整保留，不能当新目标。**T801现通用购买已支持旧附加201旁新增普通201**：shop_purchase.py239–261仅limit>1才拒附加旧堆，201 limit1走首空；_matches保护旧字段。现session/UI无该旧限制，不能重复T1182初版错误或改通用购买规则。

最小可玩路径：future fresh057核原资产→正常NPC33买普通201×1（建议≤2500GP）→正常NPC57买878×1（建议≤5000000GP），各用当次目录和85/BE→新fresh或完成取得后明确独立prepared前像→正常背包选878及唯一普通201、预览取消零发→唯一C3三证→硬刷新零重发、必要完成态恢复、正常退出。所有源/目标槽由实际选择/receipt确定，不固定历史21/25。两笔取得总上限建议5002500；无需回城、跨图、学习、宠物或重施旧材料。预算及路径正式合同由root冻结，本文未启动driver。

唯一当前配置缺口：root未来固定读取201/878/5910各完整49数值及唯一计数，并核唯一878 effect3/1/3（沿既有3×54、LIMIT4，只配置不读账号）。普通购买22生成字段从同一49行精确投影。当前营业/税/slot/quote必须fresh9C验证；历史原sale不可冒充当前。未核则不开实服。这个有限部署前件不需要新随机研究、第二账号、GM或新增地图。

## 最小产品接口与实现路径

沿现`/api/inventory/enchant`六字段、EquipmentEnchant/EquipmentEnchantSession、同一submit_economic共享锁和write guard，不新建intent/API/owner。建议追加唯一可信profile：

`{profile_id:'refined-strength-stone-878-v1', material_item:878, target_items:[201,5910], quantity:1, option:8, option_level:1, random:false}`。

- `gateway/enchant_profiles.py`精确追加到875/311/319/876/877末尾，ordinary_record/enchant_target材料白名单同步；模型已用self._profile.option/option_level与random构造后像，原则无需改状态机，保持旧五项public字节和规则。
- `gateway/enchant_purchase_profiles.py`新增ordinary-878-v1/offset112139及其完整生成配置和真实新配置证据；shop_purchase_profile自动汇入，通用购买模型/session/UI不改。未核部署不得伪造current_configuration证据。
- `web/equipment-enchant-ui.js`追加严格第六profile、材料与普通目标白名单、精确六项能力前缀；旧1/2/3/4/5兼容与所有未知/重复/错序/类型拒绝不减。既有两槽选择/预览/取消/确认与三证历史复用，跨材料/能力撤销和迟到收据继续核。
- `tools/check_enchant_configuration.py`可沿显式lazy独占模式增加固定--material878；旧875/876/877 SQL字节/默认可用性保持，无任意ID/SQL。这只是下一子任务建议，本轮未改工具或查询。
- Standalone当前state直接调用enchant_capabilities、现API直入enchant_inventory；没有新公共字段或dispatcher。正常流程验收复用现RefinedFlow/纯资产helper参数化，不能把新行为交付缩成新增验证driver，也不能重跑旧main。

有限可玩验收应实际看到新物品正常取得→取消零POST→一次材料85/C4/目标85确认8/1→非目标两旧201、九timer、八宠/完整经济守卫→刷新/恢复/退出；拒绝/partial/恢复不补ACK、count1与多件、错option1/2/4、result2/3/4、完整source/UUID/代次/共享锁以真实模型离线验证。实际穿戴力量收益、随机、其它目标、长期/SQL保存与Windows分列，不能从属性名宣称已验。后续所选保存只能由新实际后像决定槽/串号，不预造。

29项有限原证/当前支持集/历史资源检查通过，检查不是玩法验收。未运行默认回归/浏览器/实服/查询；原失败及过去错误版保持。全部输入/产物SHA另列，完成停止。
