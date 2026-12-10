# T1205 · 首次 877 实际取得独立验收

结论：本次**取得阶段**有限验收通过，无需重复采购。报告仍为原 `observed_refined_acquire_requires_root_review`，本独审不改原件。实际807完整入图，依次购买普通201×1、普通877×1，正常关闭807并offline808、lease released；没有C3施用、移动、回城、恢复或保存SQL。本结论不预先验收下一prepared施用。

## 原包与真实模型

35条原记录、全部epoch807、接收时钟有序；原66/八67/68/43/44/4A/46完整entry通过现生产解析/生命周期证明，与report和root_fresh_raw及root-audit.entry全等。46保留既有原双捕获形状，不虚算两次不同业务。

每商人恰两个实际9C，解码后的完整目录相同，分别为NPC33税100、201报价2500与NPC57税100、877报价5000000。对应正常预览取消未增加send157；完整请求冻结真实npc、resource、revision、目录slot、七字段expected及独立request_id。

- 第一笔：原85把普通201×1写入当次首空槽20，完整 option/option_level/duration/synergy/synergy_level 全0；原BE为4169079835，精确扣2500。
- 第二笔：原85把普通877×1写入下一首空槽21，完整五附加字段全0；原BE为4164079835，精确扣5000000。

逐笔直接构造生产 `OrdinaryPurchase`，只按实际85解析更新完整pocket、再按实际BE绝对余额推进模型。85后仍pending，BE后confirmed；生产public加真实session envelope后与实际receipt、after.world.shop_operation **全部字段全等**。原重放使用局部派生replay_sequence 1/2，它不是原线包带的序号、不是事务ACK或SQL serial。两笔原包与模型轨迹保存在 `audit.json`。

总GP4169082335→4164079835，差5002500；201/877请求ID不同。四open/四close/两buy加login/select/logout恰13POST全200。末态send只有100×1、105×1、155×4、157×2；无send114/C3/scroll/resync。最后catalog为空，两个confirmed原收据完整，没有未决经济请求。

## 完整资产与长离线映射

独立对70个完整在线快照（steps、root arm/dispatch、driver observations）重新调用真实877 acquisition helper，每个只归一截至该时刻已完整确认的purchase。包括两笔之间/预写窗口，全部通过；最终helper结果与root-audit.acquisition_assets全等。八口袋宠decoded/120B/hash、所有未变化库存和装备、GP业务归一、14stats/经验/任务/技能/SP/44技术沿完整守卫。budget始终5、effects为空。

槽1/8593×93、槽15/876×9、槽19/已附加201 option2/level1继续全八字段保护，未被新同ID201替换。原宠物全局生命保存债仍不宣布解决。

再次调用冻结CROSS，读取真实804原包和root_failed_current，重算804→807映射与report/root-audit **全等**：六pocket type2各下降3029秒，根审wall上界3044；三equipped type1各下降3秒，在线包络上界23；没有把离线gap计入type1。当前UTC与monotonic间隔约5.01894秒一致。九timer均仍正，未出现到期删槽或未知变化。原804末态budget5/空effects继续保持；未扩展旧45/BC例外。

本轮没有75/B0/BC/45，latest与fresh初态全等。保存端点来源明确为**实际初始66、零move且latest未变**：[94,107]；root-audit movement_raw_verified字段在本次表示该零移动分支已核，并不意味着存在原75。最后完整在线快照之后捕获文件无晚RX。

## 来源、认证、关闭

582项执行源逐文件SHA与运行report全部一致，独审结束再次核同。执行commit为1d10070acc6007c23259bf0b1a6cbed6959a670b，已加载后端为eb73db8cdd3ec887ef3e56100fa850a1e08ec798；runtime分别保存execution_source_commit与source_commit，未混作同一来源。runtime.driver_source_sha256与report完整源表一致，deployment/runtime/active lease/wrapper SHA互相绑定。

单一认证边界epoch807/retry0；正常角色slot0/arlen1707/057原entry，只有100/105游戏认证。原runtime offline806、active lease前件806，原报告终态与root捕获offline-after的mode/phase/epoch/retry/world/pending/transport/ready/connected/latest全等；offline808、world/pending为null、ready/connected false，last_close为epoch807 complete且roles login/manager/zone。released lease对应原report/raw SHA与offline808。

本轮只检查已经捕获的本地状态和证据，没有调用attest/HTTP/进程或重新证明当前实时网关状态。root负责其后新的prepared lease和fresh原包，不应以本报告重买。

## 可复现检查与原失败

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B var/t1205/audit.py` → `independent_finite_acquisition_verified`。脚本不导入root wrapper，不调用其main/attest；只加载纯CROSS/生产模型/解析函数。

首轮脚本误将原catalog row直接当请求expected（expected实际为kind/resource/base_price/tax_ratio/quantity/total/profile_id七字段），断言失败。`audit.failed01.py`、`audit-01.log`完整保留；按既有公开quote schema精确修正检查后 `audit-02.log`通过。未修改产品、原report或原包，不是实际购买异常。首次只读字段巡检还发现raw无sequence键；后续明确使用派生重放序号，未补造原序号。

边界：仅正常取得及当前资产/关闭的原包验收，不证明877真实施用、option4效果、强化失败分支、SQL所选保存或全角色持久性。原876 failed历史保持。源/输入/本交付SHA另存 `SHA256.json`。
