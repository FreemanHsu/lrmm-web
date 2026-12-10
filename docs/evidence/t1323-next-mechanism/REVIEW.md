# T1323 · 普通881原机制有限核查

结论：**881「精炼的智慧石」属于已核固定C3 kind0附加族，原分支产生option64/level1，可作为下一独立profile候选。** 不是按编号或名称推断：本轮重新读取完整49数字、唯一effect并复核17协议/6普通生成窗口字节。当前产品不支持881，当前服881配置、新fresh目录、取得/施用/恢复/保存均未知。880实际是否收束由root决定，本轮未介入。

两个必须区分的点：原客户端名称是“精炼的智慧石”，描述却写“幸运+1”；原证只确认mask64/level1，不能宣称实际智慧/幸运/命中收益。64是bit6，能完整放入u8；**不是u8最后一个可表示bit**（bit7=128也可表示）。本轮没有核其它材料或所有消费统计分支，不宣称881是全族最后一个合法选项，也不因此开放128或未知物品。

## 原证与字段

主库只读基线10544fe5df71bc594925b67b946e602cbe6c02e1。沿T1307脚本使用RawExt以rb读取静态S_Data白名单，不读取账号表/配置或SQL。原始镜像路径在evidence.json；整镜像未重新扫描/哈希，每个取出的静态表核已知SHA。

- s_item.MYD SHA73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348；唯一881完整50字段（除name外49数字），offset **112547**。非零仅idx881、price10000000、type4、maxCnt999、equip_type1、ech_type0=3、ech_typenum0=1、ech_x0=6、restrict326，其余40项0；完整fields/numeric_fields/rawhex保留。相对880只idx/name/ech_x0三字段改变。
- s_ItemEffectiveData.MYD SHA8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a；881唯一effect **offset36444，3/1/6**，原hex `0338383108ceefc6b7c3fbd7d601330131013604d4ddcede`。
- 原item.sct SHA57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323，881唯一行名称和描述原文保留，未修正文案矛盾或推导收益。
- 普通201/5910两完整49行重新从同原表读取：offset26262/337383，字段逐项核同T1182固定证据SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1。两者type1/原装备部位有限前件可复用。首批建议仍限普通完整八字段单件、旧option/level0且其它aux0，不能对已附加的旧201重施。

证据文件SHA **68fdf9eb6f80f0a21360df4317f09ef929e2b52cc1dd675b4273de6efe34be4b**；包括原表/执行文件来源、完整881与两目标字段、窗口start/end/hex/SHA、客户端行和历史目录，未假造当前配置或真实结果。

## 固定机制和确认界线

复用已冻结客户端0048400f..004840ed正常材料入口与00487533..004876ae选择/发送：四字节 `C3 00 target_slot material_slot`。服务端HZC_Request_Enchant→UseItemToItemPocket→EnchantItem原链保持。

080a8a18..080a8a45调用GetEchData(3,1)，881原值6；080a8a4e..080a8a52要求旧option_level为0；080a8a58..080a8a6a检查IsRestrict(6)。326&64非零进入固定分支，不到随机入口080a8b88。080a8a7a设置result1，080a8a9f写level1，080a8aa3..080a8aa9实际执行 `1 << 6` 并写低8位，64无截断。原窗口是字节重新核同及既有反汇编摘录，未批量反汇编。

080a885b..080a8900仍先RemoveMyPocketItem消费1/末件清槽85，然后C4 kind0/result1/target，最后完整目标85。验收仍须材料85→C4 01 00 target→目标85 option64/level1三证；不以HTTP、目录或恢复68补ACK。旧附加目标拒绝C4 00 00及静默/非原子/错序/旧代未决均不能自动重发；固定材料result2/3/4或错误mask不能成功。不推断实际服每次都可成功或实际穿戴收益。

原MakeNew、BuyItem容量/扣款、目录、首空口袋分配及网络记录无serial的六窗口SHA核同，881 type4/max999/零duration与共鸣生成字段满足现普通生成子集；不是新堆叠或购买规则。

## 普通来源与当前缺口

原s_npc_sale.MYD SHA21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc：NPC57/kind2/item881/ratio50，offset7870，10B `ff390002710300003200`；NPC77 offset11150，同项 `ff4d0002710300003200`。首批仅建议既有NPC57，不扩NPC77服务。

T800归档report SHAe1a6666f4a37ad62437c9c9c3106a5c9da3c637cab559627168d854183e62845：步骤4与11两次独立NPC57目录含881/kind2/slot28/base_price5000000/tax100；步骤12–15只是第二目录持续投影，共六处原记录，不能算六次独立观察。**这是历史目录，不是881购买或当前可买证明**；未来实体/槽位/税/价格只能取fresh目录，不能固定28或旧revision。

本次实际调用当前只读enchant_capability(881)拒绝、ordinary_purchase_profile(881)返回None；cap列表止于已实现880（八项）。最小后续范围仍是现profile/provider/UI/helper/两phase封闭追加，建议名称refined-wisdom-stone-881-v1仅待root冻结，材料881/普通201与5910/quantity1/64/1/randomfalse。无需新API、intent、认证或驱动；UI以原物品名和64/1说明，不造幸运或智慧收益。

依赖：root后续先用现固定配置工具核201/881/5910完整49及item/effect计数，预计唯一effect3/1/6（不能预填actual）；T1323结构提供item_row.fields/numeric_fields/original_targets，字段完整。再以880收束后的真实fresh资产、普通NPC33目标≤2500和NPC57材料≤500万取得，旧所有附加201/其它物品/八宠/九timer严格保留。取消零POST→唯一实际三证→硬刷新零重发→完成态恢复/正常退出→必要所选保存分别验收。当前配置/来源/历史/真实消费明确分列。

## 有限验证与停止

14项原证断言通过，checks-01.log/finite-checks.json。read-source-01原日志保留；02只补重新读取201/5910两固定目标与T1182逐值核同。一次中间显示脚本误取不存在的窗口label导致KeyError，仅诊断schema误用，inspection-note.json记明；源读取/窗口核验未失败，未覆盖原件。没有运行实际driver、查询、浏览器、网络或服务，没有修改生产/测试/公共文档、默认回归文件、缓存或Git。本轮仅var/t1323，有限结论交root后停止。
