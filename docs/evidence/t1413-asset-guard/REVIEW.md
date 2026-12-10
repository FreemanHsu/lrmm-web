# T1413 交付

仅主库独占var/t1413，未修改公共源码/文档/树/服务。纯helper完成，root外壳接入/实际验收另做。

- asset_guard.py：entry_proof、validate_step、compare_entries及精确_duration。调用契约见CALL_CONTRACT.md；保留完整实际原包/生命周期/收据/owner/非源/全经济与九timer，不增加协议编码器或发送器。
- check.py：13组有限离线检查通过。唯一历史输入为已归档845真实完整entry；后续8F/BC/53/8E/67与新entry是明确synthetic包，用生产PetLifecycle/PetSummon/PetRecall生成完整行/收据，不假造已实服成功。
- 覆盖三槽各一次召唤+收回、完整源/缺控制/未决拒、错误epoch/代次、额外发送、合法空heartbeat及bool/超界、非源真实BC非vital拒绝、非源HP自然BD、真实ownerBD、不明owner变化、源准确min clamp/多降1拒、输入不变；新entry原67证明MP回退只列观察、完整非生命/经济拒、缺68拒、九已知timer真实新68减少、到0拒、额外85拒、三3709正值/超界/总时间拒。

首轮check01保留4个错误：新helper与fixture误传list给现apply_skill_effect_snapshot（实际接口是原tail bytes）；已改为通过map_entry验证后的**同一原66尾段**，fixture使用明确synthetic空尾。其余六组首轮通过。另root提醒空heartbeat需按T1385既有规则隔离，before02源保留当时过严草稿；修后直接复用command_writes/heartbeat_count/heartbeat_progress，不自造协议或忽略所有send。check02 11项通过，最后补owner/非源自然更新、九timer/到期/额外包反例后check03 13项通过。所有原日志保留。

边界：root负责fresh角色/所有权/源845唯一映射、站立party/无战斗/空锁、动作预算/实际请求prefix、真实UTC+mono在线包络、native完整性及正常close。本模块不同entry只核W1→W2资产端点；不能证明native中间全经济没有变化，不能把活动MP回退、口袋召回clamp当修复/保存ACK。未知变化始终停止；不自动重发、恢复、召回剩余。compare_entries owner全stats严格（新entity除外），不猜native期间主人自然回复。

冻结helper SHA `2ba23e0c46e150508ac3d730f265ead7b8d212376009610d55abc5428ac474dc`。
_duration AST原段（无末LF）SHA `b0022ae76250628c31e1def5366900020e22e90bdacd2e45e85c2bf35f73b359`。
冻结后仅补此文档/manifest，完成即停止。不提交公共库。
