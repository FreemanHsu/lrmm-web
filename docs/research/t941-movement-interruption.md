# T941 actual02：移动中断有限定位

2026-12-09；只读分析，未改driver/产品、未联网。实际源 `df4b8187`；主库 `var/t937-weaken-actual02/report.json` SHA256 `518a937ddcef56260cbb5635586aa2eb91a4386d6c519304857ed6175288d4fc`，`packets.ndjson` SHA256 `edc962e9b22914679b7c8d2c985813b1deefb3310c9663bdfc0f4b5bc444e51a`。所读walk、world-player、live-connection、navigation、owner_pet_session五文件hash均与report冻结值相同。

**结论：driver将宠物投影revision误作队伍身份稳定条件，是此次same_context失败的充分原因；不是重规划次数耗尽。** 第一次移动前 `pet_roster_revision=18`，之后为23。五条真实BD分别使543 HP/MP各+10、2035 MP+19、2034 HP/MP各+19；三活动宠仍相同slot/resource/generation/variant，唯一额外变化为projection_revision。`gateway/pet_lifecycle.py`每个新合法事件递增revision，`owner_pet_session.py:131–194`把这些stats更新发为owner_pets；`live-connection.js:140–168`因此更新ownerRevision。walk保存旧ownerRevision并要求`l.ownerRevision===c.owner`，该项必为假。产品`trackPartyMove.current`本身不比较该revision，比较真实actor引用/generation/variant；`ownerPetActors`明确保留stats-only更新的actor对象。

同次确有独立碰撞变化：三个6A把collision revision12→15，新增27个阻挡格，中心[114,114]、[119,108]、[118,93]。所以产品因collision引用/flags变化报告invalidated合理；driver的“仅碰撞变化”分支又被正常HP/MP revision挡住。现记录没有浏览器逐项布尔/对象引用，不能声称其他项全部为真，也不能把75/76当到达证明：唯一72后收到75 `[92,109]→[100,106]`（`755c6d646ada0cf116`），三76目标依次[99,106]/[98,106]/[97,106]，pending已清；保存的是起点/目标与deadline，不是最终到达。零98，正常offline546；学习/5SP结果独立保留。

**最小诊断与修复建议（尚未实施）：** 在原walk失败处一次记录same_context各布尔、旧/新ownerRevision与collision revision、active actor的slot/resource/generation/variant、原plan、实际sim cell/target/action/route.length/segment及`partyMoveProgress(originalPlan, actors)`，不要记录整个对象或凭据。将单一ownerRevision相等改为精确活动成员语义核对：同world/sim/nav/stream/epoch、同actor引用/slot/generation/resource/variant，须真实collision变化，revision只允许由已审的同代vitals更新解释；复用现资产check，不能忽略身份/装备/经验等保护差异。仍等待所有原成员空闲且**原始endpoint全部reached**，才允许一个新的普通移动点击，保留次数上限；stalled/未知或原目标未达仍停。加一项“同代vitals+碰撞更新可继续”和一项“换代/variant或未到原endpoint必须停”的离线检查即可。不要放宽产品目标门禁、改服务器位置或重做学习/分配。

范围：仅定位原driver过强上下文判据；未证明此次到达、后续003路径可走或9可施放。无新增var产物。
