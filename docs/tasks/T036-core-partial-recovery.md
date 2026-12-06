# T036 真实67首包边界恢复探针（仅编写，禁止执行）
基线27a79ff。主agent已完成8次普通击杀后新419自然核心→口袋1:3、单81→67→自己87、恢复重登、SQL原六serial保留+新serial；最终offline112/(53,188)，总7宠。运行网关72780，HTTP18800，主agent独占任何新实服操作。
目标只编写 tests/browser/test_core_recovery.py 和docs/tasks/T036-core-recovery-delivery.md，不执行任何联网/游戏/控制台/SSH/进程；可py_compile仅。必读tests/browser/test_hp_recovery.py/test_npc_recovery.py/test_core_live.py、gateway/standalone.py/core_pickup.py、docs/research/core-pickup.md。
探针StandaloneBridge子类，不开HTTP端口、先检查原HTTPgatewayoffline。实际GameClient由主agent稍后运行，复用既有隧道。同一角色操作只有探针，所有其它工具离线。
以当前112已有视野419/420作有界自然普通战斗（maxkills150,maxseconds900），所有攻击/停止通过api_post，不发管理命令、不改概率、不用物品/既有宠物管理；health<50%停止。记录before所有7宠/库存，不使用历史固定entityid或coreid。只把本轮击杀后新generation且同species/附近的kind1当候选。
需要靠近时可以send_move四个实际活动slot都给核心可走cell；限制步数/无进展次数/clock deadline等待，不盲重发；不可走或停滞就退出partial，不绕过网关。怪物攻击可用主人和现有3pet（实际slots/hp）自动接近；每target30秒超时停止并记失败，避免循环相同stalled target。
发送一次/api/core/pickup后，Probe.on_packet先super应用真实67；当armed且67新storage1候选导致operation仍pending时，保存actual hex、epoch、operation、world.pets/inventory，abort自有socket并raise ConnectionResetError，不继续读缓冲87。首次67目标确认成功后只能切一次。
等待自动重入ready+epoch新且pets_snapshot_complete，新slot/resource只增1，所有旧7宠identity和库存保持（HP/经验可合法变化），81总数始终1，旧epoch请求拒绝；再正常logout/login核对保存。finally正常logout/cancelownedtasks。
输出status passed仅真实自然核心+切真实67+恢复/重登验证完成，没样本则partial_no_random_sample，绝不假成功/不消费既有新核心。报告含commit和源sha、步进、cut原始非认证67、新记录、单81数量/旧epoch、ended_offline；var/core-recovery独占输出（脚本执行时才写）。主agent负责运行、SQL/serial核对与最终验收。无提交。
