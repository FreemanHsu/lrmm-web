# T804 · 311 随机附加属性有限契约

2026-12-09，分派基线6126c28。状态：原静态证据已交付，待root有限验收；研究停止，无实服操作或提交。

独占文件：tools/research_random_enchant.py、docs/research/t804-random-enchant.md、本任务记录、var/t804-research/**。未改公共代码、CURRENT/FEATURES/CONTRACTS、配置缓存或原项目；共享生产只读，无worktree。

已读CURRENT、CONTRACTS顶部、T790报告/脚本、T798报告/生成脚本、NPC sale读取工具及现有equipment_enchant/enchant_profiles。复用既有C3、875闭环、201/5910完整配置和购买生成机制；只补311精确效果/配置、随机删除表、结果2/3及原反馈/正常静态取得路径。

关键交付：失败按rank而非kind，纠正T790旧说明；201 rank3的ect_broken_rate60、5910 rank0无行。result2消耗材料但目标原样85；result3先删除目标85，再材料85/C4/目标重复空85。三证模型须允许未变目标收据和C4前删除，不能将正常随机失败判无消费拒绝。原随机边界为GetRandom(101)>50成功，失败且rank存在再GetRandom(100)<=broken删除，不展示简单50%成功率。

311静态正常来源仅057 NPC77[155,50]、sale kind2/ratio50、物品price0。NPC77 menu_type2、sprite44、菜单买@卖，但原正文称未开门，当前营业由root真实9C裁定。现有parse_npc未登记77导致一次只读解析拒绝，原因与新SCT字段已归档；未把工具范围当产品缺陷、未改解析器。

验证：脚本原源实际成功，全部hash/精确字段断言通过；11有限窗口及原消息表核同。根交付前已复跑JSON逐字相等、Python AST通过（见同目录verification.json）。这不是产品测试或实服/随机/保存通过。无SQL/网络/游戏/Chrome/进程/凭据访问，无概率修改或资产生成。

root可从var/t804-research/evidence.json直接读取部署核查字段与契约，已即时同步主要发现。后续由root实施同API/profile扩展及按风险选择真实流程；319升级/制造、未出现随机结果及罕见切点继续独立欠项，不阻塞覆盖主线。当前JSON是必要证据，里程碑清理前归档；本任务无临时分支/worktree可删。

## 零价购买有限追加（已交付并再次停止）

root已核311 price0后指定检查当前正价限制。仅扩原工具`--zero-price`模式、报告本小节与独占var；新证据`evidence-zero-price.json`，原证据字节保持。核实原GetCur/MaxTaxPrice均将0保持0，BuyItem无正价门槛、加袋成功仍85，外层SetAsyncGold无同值省略，故零价成功必须准确新增85＋实际同值BE。失败也可同值BE，单证不确认。

八个有限窗口与三个价格常数已hash核同，脚本两次新输出一致、AST通过；未做SQL/API/游戏/浏览器/进程/生产修改。保持原普通生成与取得限制、未知价格不能当0。root负责最小quote/收据/UI扩展及实际9C/成交/恢复；本任务再次停止。
