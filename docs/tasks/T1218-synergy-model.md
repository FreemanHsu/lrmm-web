# T1218 · 普通1018装备共鸣阶纯模型

按 T1217 固定合同新增 `gateway/synergy_upgrade.py`；仅纯 capability、完整记录准入、严格 kind2 C4 codec 和有序消费收据。复用原 `enchant_request(target_slot, material_slot)`，不增加包、API、transport、随机算法或产品共享接线。1018目标是袋内装备9004，不是宠物；当前运行配置核验及能力部署由root负责，本交付不宣称当前配置已核同。

能力精确为 ordinary-synergy-upgrade-1018-v1 / material1018 / targets[9004] / quantity1 / min1 / max24 / random true。源完整八字段、普通aux0、count1..999；目标必须现9004可信provider的type1/部位6、count1/duration0、synergy_level1..24，option/option_level/synergy保持原字节范围。完整pocket所有记录严格真int、canonical slot键、原线宽范围；冻结全前像，不能用bool/float等值绕过其它库存保护。

接口按合同：synergy_capability/material/target/result 与 SynergyUpgrade(request_id,material_slot,material,target_slot,target,pocket)，三个只读属性、public/observe/observe_result/finish/writable。writable仅在无结果/未终态且全pocket前像完整相同时返回true。请求/模型不执行IO或修改传入背包，public和capability均深复制。

原 SynergyItem `080a81b1..080a8243`：C4→RemoveMyPocketItem→目标85，Remove返回不核。因此只允许同次匹配C4（两槽及全袋仍前像）→源85恰少1或清槽→目标85仅synergy_level±1，才能confirmed。源包/目标包必须由各自实际slot提供；同时后像、错槽、缺C4、非目标任意变化、目标已变而源未扣均conflict。新68/full或外部finish只能unconfirmed，不能补ACK。字节校验仅C4/result0|2|5|6/kind2/target0..79；旧kind0 codec与五profile不改。

public精确十字段沿T1217：初始expected_after.target=null，第一合法0/2且目标匹配后才形成±1预期；5/6为原target，且只有完整前像未变可rejected。result2仍是实际消费的confirmed降阶，不当拒绝或自动重试。UpSynergyLv `08064560..080645e4` 对普通L1阈值10000，伪result2视conflict并保留真实result、target预期仍null，不造level0。

根已确认的异常形状：observed只保留有序前缀，不能出现target真而material假；首个实际结果永不被后来的矛盾C4覆盖。wrong-slot首C4和L1伪2保留actual result、expected_after.target=null。相同C4或85且整个当前pocket相同可幂等，绝不补证或新增消费。所有终态锁存，迟包不能把unconfirmed/conflict提升confirmed；非法API参数在pending时原子抛错，不改收据。

有限验证：`var/t1218/tests-01.log` 首轮12项新测试+20项原EquipmentEnchant测试全过。新测试用真实 inventory_delta 解码合成85，覆盖count1清槽/2与999余量、L1/2/24升降、完整有序路径与其它排列、原非原子目标改变但未扣源、缺证恢复、全袋改变/非真int、拒绝/错槽/L1、相同与矛盾重复、参数原子性及终态/别名。没有模拟实服或用测试数代替实际玩法验收。

`var/t1218/public-fixtures.json` 由测试 `public_fixtures()` 调用真实模型生成十场景，供T1219只读跨核：upgrade、downgrade、rejected5/6、partial、non_atomic_no_debit、invalid_l1_downgrade、wrong_slot、contradictory_result、before_result_change。明确synthetic=true/actual_game_server=false，内附模型SHA；不含伪造实服事件。`sources.json`记录所读合同/原审/现provider/codec SHA，并核对归档21窗口各自原bytes SHA；完整原源SHA为已归档原证引用，不冒称本批重读整个二进制。

本次无测试失败；首轮日志原样保留。`sha256.json`包含交付源码、fixture和日志指纹。仅三指定文件进入单提交；无公共session/UI/Standalone改动，无网络、凭据、SQL、浏览器、游戏、服务或共享缓存操作。交付后停止，公共锁、写前RX floor、同代身份与实际验收由root接线独审。
