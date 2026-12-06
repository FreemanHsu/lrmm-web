# T036 真实67首包边界恢复探针（仅编写，禁止执行）
基线27a79ff。主agent已完成8次普通击杀后新419自然核心→口袋1:3、单81→67→自己87、恢复重登、SQL原六serial保留+新serial；最终offline112/(53,188)，总7宠。运行网关72780，HTTP18800，主agent独占任何新实服操作。
目标只编写 tests/browser/test_core_recovery.py 和docs/tasks/T036-core-recovery-delivery.md，不执行任何联网/游戏/控制台/SSH/进程；可py_compile仅。必读tests/browser/test_hp_recovery.py/test_npc_recovery.py/test_core_live.py、gateway/standalone.py/core_pickup.py、docs/research/core-pickup.md。
探针StandaloneBridge子类，不开HTTP端口、先检查原HTTPgatewayoffline。实际GameClient由主agent稍后运行，复用既有隧道。同一角色操作只有探针，所有其它工具离线。
以当前112已有视野419/420作有界自然普通战斗（maxkills150,maxseconds900），所有攻击/停止通过api_post，不发管理命令、不改概率、不用物品/既有宠物管理；health<50%停止。记录before所有7宠/库存，不使用历史固定entityid或coreid。只把本轮击杀后新generation且同species/附近的kind1当候选。
需要靠近时可以send_move四个实际活动slot都给核心可走cell；限制步数/无进展次数/clock deadline等待，不盲重发；不可走或停滞就退出partial，不绕过网关。怪物攻击可用主人和现有3pet（实际slots/hp）自动接近；每target30秒超时停止并记失败，避免循环相同stalled target。
发送一次/api/core/pickup后，Probe.on_packet先super应用真实67；当armed且67新storage1候选导致operation仍pending时，保存actual hex、epoch、operation、world.pets/inventory，abort自有socket并raise ConnectionResetError，不继续读缓冲87。首次67目标确认成功后只能切一次。
等待自动重入ready+epoch新且pets_snapshot_complete，新slot/resource只增1，所有旧7宠identity和库存保持（HP/经验可合法变化），81总数始终1，旧epoch请求拒绝；再正常logout/login核对保存。finally正常logout/cancelownedtasks。
输出status passed仅真实自然核心+切真实67+恢复/重登验证完成，没样本则partial_no_random_sample，绝不假成功/不消费既有新核心。报告含commit和源sha、步进、cut原始非认证67、新记录、单81数量/旧epoch、ended_offline；var/core-recovery独占输出（脚本执行时才写）。主agent负责运行、SQL/serial核对与最终验收。无提交。

主agent已审阅全探针并提交76104b7；2026-12-06启用唯一实服租约，持有者主agent Probe。HTTP72780保持offline，复用其自有隧道，不开第二HTTP服务；初态112/(53,188)、7宠（新419槽1:3）、3704×986。最多150杀/900秒，仅普通战斗取得第二个自然核心，真实新67应用后切一次自有连接。无其它角色执行者。结束正常logout，再SQL比较前7serial。

## 首次主agent执行结果
76104b7真实1杀取得候选id53/resource419/variant1/(55,194)，唯一81后没有67/87/86，网关3秒unconfirmed自动重同步，七宠未增加且地面核心仍在。40秒切点等待超时，正常下线112/(55,193)，结果failed，不是恢复通过。保留var/core-recovery和docs/evidence/t036-first-probe-{failed,sql,assets}.json。只读SQL七个serial及槽位与T031一致，库存除duration保持。T039独立复核运动时序，探针4项离线应用回归已通过；字节常量均为单字节，无转义错误。

T039修复后探针准备：新--output独占目录/--expected-pets核验当前基线；不把75起始tick当完成，approach按实际cell/target圈内一步确认。攻击后先无经济resync，等新66/68和新的70，核对候选id/kind/resource/variant/cell后显式新epoch重选，原generation不跨epoch复用。这是临时客户端差异；单81与真实67切点仍为唯一可通过标准。

第二次运行租约（主agent）：仅当默认回归通过后启动var/core-recovery-second；同角色7宠、112/(55,193)，HTTP72780保持offline且无其他probe进程。新Probe独占角色；有限150杀/900秒，攻击后先同步位置再显式选新epoch核心，81仅一次，67后切点。无控制台并发。

## 第二次主agent验收
基线fe51664，实际12次普通击杀，原始新70：id111/resource419/variant1/(79,89)/generation59。攻击后位置重同步，epoch2显式重选同id/resource/variant/cell、新generation9。角色权威静止(78,89)，无需额外approach移动。唯一81后真实121B新67→storage1槽4，intent仍pending且own87_applied=false，保存cut后关闭自有连接；epoch3重入8宠，旧epoch请求拒绝，无81重发；正常下线/epoch5再登录仍8宠。最终正常offline112/(78,89)。
只读SQL七旧serial/归属/槽位完整保持且新增一serial，与slot1:4/resource419相符；30条背包/装备数量槽位一致；3704×986不变。证据t036-core-partial-{recovery,cut,sql,inventory-sql,save-comparison}.json。成功仅覆盖真实67已应用/87未应用切点，不代表86归属、满20、所有断线边界或完整宠物管理已验收。第一失败仍保留，不覆盖。游戏及SQL控制台租约已释放。
