# 八 B　出战宠物生命、魔力与位置

本项用合成报文与前端事件验证。没有连接原服、查询账号或数据库、读取现场记录，也没有浏览器实测。

## 跨图与四项数值

- 新入图按当前 `epoch`、`entry_generation` 和连接重建宠物栏。原有 `67` 记录和 `68` 完整性标记、`BC` 整组 14 项属性、`BD` 单项绝对值的解析规则保持不变。页面使用当前投影中的 `stats[10..13]`，依次为当前 HP、当前 MP、HP 上限、MP 上限。更新投影不改初始记录。
- 战斗栏、成员概要、宠物详情共用 `PetUI.petStatus`。独立网关模式检查当前地图和连接、宠物栏版本、当前槽位、宠物代次和资源、属性版本与四值。只有 14 个有效无符号 16 位数、`stats_current` 为真、HP 别名吻合且当前值不高于上限时才显示数值。错误身份和不完整属性显示待同步。无代次的旧事件不能改写已经采用 `owner_pets` 的本方宠物。
- 合成例中，同槽、同资源、同代次编号也可能来自另一次入图。旧值 HP 90/100、MP 60/80 进入新图后按新记录显示 HP 42/76、MP 14/35，后续 `BC` 与 `BD` 可再次降低四值。旧地图上的对象和旧选中项不会复用。
- 入图后的代次编号不代表跨图永久身份。已有 [T874 加载上限研究](../../research/t874-pet-load-cap.md) 记录了早期较低上限可能限制当前值的机制，[T1006 保存核查](../../tasks/T1006-active-pet-vitals-save.md) 说明了保存证据的局限。此次没有推断原服存档，也没有按旧地图数值补满 HP 或 MP。

## 攻击后位置

1. 入场沿用既有规则。主人已可信静止、没有待确认移动、没有战斗目标且位置未受攻击影响时，允许以 `owner_stationary_report` 为起点。普通主人位置投影 `owner_projection` 只供显示。若宠物属性可信但位置缺失或未确认，保留四值并提示“位置待确认”。
2. 网关在宠物普通攻击 `7A` 写出前核对身份并记住当前运动记录。发送成功后，仅在该宠物仍属本次入图、同一代且记录未替换时撤销旧静止位置，并递增运动版本。写出后即使怪物在等待发送完成期间死亡，也撤销旧位置。若期间已经收到新的 `76`，保留新记录。拒绝写出不会撤销位置。
3. 网关用 `pet_position_uncertain` 事件通知页面，同步地图、入图代次、运动槽、宠物代次和运动版本。宠物栏 0–2 对应运动槽 1–3。事件不清除移动等待、不模拟到达、不改 HP/MP、不发起请求。若准备下令的宠物仍在等移动确认，页面会在整组攻击发送前提示等待。
4. 旧版本的延迟更新、其他槽位或其他代次的回报不能恢复资格。当前槽位更新的 `wire_76` 必须给出相同的当前位置和目标位置才恢复静止资格。停攻或动画结束均不足以恢复。位置恢复不会解除另行维护的战斗历史、技能冷却和其他限制。原始 `76` 未携带浏览器的入场代次，网关按收到时的当前槽绑定，无法凭本项验证区分所有线上迟到报文。

主人已经静止而仅有宠物位置待确认时，停攻后战斗栏也会显示需要核对的宠物编号。页面不自动重连。手动点击会先复核位置和原有操作限制，再使用已有的 `/api/resync` 重连整个角色。若位置已恢复，点击不发送请求。同一次入图连续点击只请求一次。

网关与页面应配套更新。旧页面无法消费新事件，旧网关不会主动撤销攻击前的宠物位置。没有新增 HTTP 操作、自动重发或轮询。

## 离线复验

在工作树根目录运行以下定向用例。新测试包含同号重入、四值下降、错代、发送期间死亡或新位置到达、拒绝发送、旧回报延迟和恢复条件。

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest \
  test_phase8_pet_vitals test_owner_pet_session test_attack_target_generation \
  test_attack_after_write test_phase7_combat test_subset_move_session
node tests/js/test_phase8_pet_vitals.js
node tests/js/test_member_selection_attack.js
node tests/js/test_selected_member_movement.js
node tests/js/test_owner_pet_presentation.js
node tests/js/test_live_connection.js
node tests/js/test_pet_care.js
node --test tests/js/combat_party_regression.mjs
```
