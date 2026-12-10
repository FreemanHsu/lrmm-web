# T1246 · 1027固定共鸣升阶正常界面

共同基线2200a64d，遵守T1244。只改既有web/synergy-upgrade-ui.js及其JS测试，增加必要真实模型synthetic fixture和本task；不改HTML/world-player/HUD/API/缓存或矩阵，无实服操作。

## 能力、选择与确认

新顶层synergy_upgrade_capabilities存在时严格接受精确{profiles:[…]}，每个对象必须为冻结的1018或1027能力、非空且最多两项、无重复/未知/类型污染。合法子集及顺序变化可用；任意非法列表整体禁用，不借旧单项放行。仅新字段缺失时兼容旧synergy_upgrade_capability的精确1018。getCapability()默认仍返回当前1018对象，getCapability(materialItem)与getCapabilities()提供脱离内部引用的对象，不修改服务器能力。

材料完整记录绑定其profile，只列该profile的当前袋目标：1018→9004、1027→9003，不能交叉；切材料清不兼容目标与预览。1027预览明确固定升一级、消费1件仍需服务器完整确认，不显示随机降阶风险；1018原升/降及L1说明保持。七个DOM/API六字段不变，不传客户端profile权限、不自动脱穿、不改实际资产。预览取消零POST。

UUID生成后及本地flight建立后再次核当前能力、完整两记录、owner/epoch/stream/entry/world和共享门。能力或前像在同步回调改变则零发送并清旧选择。HTTP仅运输响应，不作为三证或终态；真实C4/源85/目标85仍通过既有严格public形状/有序观察、同请求及终态不可逆保护。

## 撤销、冲突与历史

新1027 code2只接受模型真实conflict诊断，实际result保留，expected_after.target必须None，不显示已降阶或已消费；0完整三证才confirmed，5/6零资产观察才rejected。旧1018 code2继续合法。profile_id、源/目标及UUID都加入同意图绑定。

能力撤销会废弃未发预览，但不能释放已发flight。已知pending/unconfirmed/conflict仍可只读展示并保持锁；已撤销请求内部记录为revoked，即使同代能力后来重加，也不接受迟到的confirmed/rejected释放该旧意图。HTTP晚拒绝也不能借能力变化清锁。新epoch按既有恢复边界清当前意图，原inventory_previous仍按其真实profile严格显示未明历史，不需当前能力仍开放，不补旧ACK、不重发。已确认的历史结果不因能力集合变化改写。

## 真实模型跨层与有限验证

T1245冻结提交20a21e9d28eae0016b0136133cd9537424f1529c；真实模型SHA b2903cf2201c5c6d2645f53e0ec4a9b28289a976f0316d69c4b4d3ef78b7768d。只读取得其public()产物并原字节保存为tests/fixtures/t1246-synergy-model-public.json，SHA b39b1ace9e293938b4d821ac9fbcacfc4cc35cfd30dead6285d85db148850da5。内标synthetic=true/actual_game_server=false，21类46份真实public包括旧10类、1027成功/末件/5/6/矛盾2/partial/new68/非原子/错槽/首结果锁存。默认JS组即读取此fixture逐份验证接纳、前缀/终态及跨entry历史；保留旧SYNERGY_MODEL_FIXTURE覆盖入口。没有手加epoch或伪造模型后像。

当前实际平台darwin:arm64:24.15.0，按原scripts/test.sh约定执行node --no-sparkplug。最终协同UI23组通过：原16组、默认真实模型组及6个新能力/切换/固定结果/冲突/撤销/最终门场景。相邻既有EquipmentUI24组、EquipmentEnchantUI45组通过，未运行全默认或浏览器。所有页面节点和运输为内存替身，既无真实SQL/游戏，也不把这些数量当玩法已验收。

原ui-02.log失败保留：UUID同步撤销能力时已零POST，但旧confirm早返回未重paint导致本地选择仍busy；最小在该门失败后paint，使失效预览清除。ui-03及真实模型ui-model-04/05均通过，最终源与日志SHA在var/t1246/manifest.json；未留原失败源码快照，不把最终源码冒称失败时冻结原件。

root仍负责多能力state公共接线、正常Chrome与所有实服；本交付没有开放9004已25级的操作，不重演1018，不证明1027实际成功、共鸣收益、Windows或生命保存欠项。有限单提交后停止待根验收。
