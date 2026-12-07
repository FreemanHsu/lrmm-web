# T328 — 四图共享碰撞计数接入真实网关

2026-12-07，工作树 `t328-map-collision-session/lrmm-web`，基线 `8242af9`。遵循用户调整后的交付重心：复用 T320/323/324/326 原证据，直接完成区域与 NPC 接收、当前导航投影、写前旧移动拒绝；没有新增区域研究。浏览器 T329 和 root 的生成资源、真实移动及恢复验收是同一可玩闭环的后续工作，本报告不是批准节点。

## 生产接线

`gateway/map_collision.py` 的 MapCollisionSession 在成功 66 创建世界后同步读取生成 world 的可选 region_metadata。四图 057/111/112/130 固定 profile/static_label0、256尺寸、原 XMP/SCT SHA、decoder 来源、实际有序矩形与重构尾部 SHA 均验证；运行时只读取生产 `tools/map-registered-regions.json` 并核其固定 SHA，不导入 tools 模块，不读取原客户端或研究 fixture。flags 与原 u16le 属性严格 base64/尺寸解码。测试格属性与flags是有限合成输入，不冒称原四图实测格数据。

缺 region_metadata 的旧缓存公开精确 unavailable 投影，保留既有有限 NPC 中心 OR 路径。整个 world.json 缺失也先保持 unavailable，仍由原 pre69 检查拒绝进入 ready，不把新功能变成更早的强制缓存门槛。metadata 存在但损坏、地图/profile不匹配、源/尾部/尺寸不符均拒绝，不静默降级。

当前 entry 绑定 epoch/client/zone/world/entry_generation；沿用实际接收序 skill_rx_seq。同接收序再观察无效果，不同真实接收的相同 body 各自生效。所有非 online phase 撤销私有网格上下文；旧 callback 已由既有 GameClient owner 分派隔离。新 66 重新初始化，GET/SSE 恢复只读当前投影，不从可见 NPC 集合重建计数。

6A kind5 每次调用一次共享 primary placement，位置相同或 key 重用也不去重；6B 只更新可见对象；6D 只移除对象，计数保留；6C/6E/78 kind5 在 reducer 中忽略。6A/6B parser 补上明确消费的第16B最低要求，仍接受额外尾部，不将研究合成 exact16 当作原版尾部政策。普通 NPC 对话/服务的对象替换失效机制保留。

EE 严格完整解析后提交/计 seen/记录可选非认证 capture，没有 pre69 REQUIRED、空表完成 marker 或 54 自动发送。unknown mode/op/opaque 有限诊断；mode0 只标本 entry 实际观察 initial_list_observed，complete 始终 false。共享三 primary 仍允许 EE 减少 NPC 或静态计数，不存在来源 OR 保护。

公开 world.map_collision 与 map_collision SSE 是合同的完整投影。每次已接纳 EE 或 6A placement revision 加1，保留原flags高位，低1/2/4来自当前三primary；原属性变化同步 metadata_b64 和 self.attrs。self.flags 与公开 flags 完全相同，active 时旧 npc_block_centers 不再叠加。RegionGrid 的写操作使用独立工作缓冲，本适配使用浅 fork，在新网格及完整投影构造都成功后同时提交，投影分配失败也不改旧计数/flags/revision。

普通 `/api/move` 与 `/api/stop` 的 72 请求均捕获投影身份，复用 send_guarded 的真正写前检查；revision或entry变化即拒绝旧计划，不盲发，不自动重发。沿用既有保守发送失败恢复：该拒绝可触发 reconnect，并显示需同步提示；不伪造服务器坐标或成功确认。

## 检查一：专项与相关流程

最终代码的以下108项离线测试通过（1.732秒）：

```sh
cd tests/unit
python3 -B -m unittest test_map_collision_session test_owner_pet_dispatch \
  test_equipment_session test_gold_state test_selfheal_session \
  test_skill_session test_pet_entry_session test_quest_session
```

其中新专项17项含原 standalone4项继承回归：四图元数据、坏资源不降级、NPC明确最低长度、66先初始化、无EE也正常69/ready且不重放NPC、共享计数及重复真实body、6B/6D/忽略kind5、属性/高位、坏包与投影分配原子性、五坐标换代及同rx、快照不重放、排队移动变化拒绝、旧缓存兼容。`git diff --check`通过。没有真实网络、资产操作或缓存构建。

## 检查二：宽范围回归的明确限制

曾运行一次全unit发现2758项/177.149秒，结果2 failures/114 errors，不能记全套通过。运行时包含沙箱无法创建本工作树var、未复制的生成资源、最初66缺整图文件即提前拒绝（已恢复旧 pre69 门槛，受影响最终相关套件通过），以及既有合成NPC包缺第16B。

已将需要更新的他人测试交给root，未越权修改：`test_npc_session.py` 两个resource replacement、`test_npc_blocks.py`、`test_pet_revive_dispatch.py` setup与 `test_shop_integration.py` pending_npc_reuse。应补实际NPC额外byte，不放宽生产下限。单独NPC suite其余10项通过；revive dispatch四项均在15B setup被新下限拒绝。没有为清除这些环境/fixture失败重复整套或新增研究。

## 交付范围

本任务只改 standalone、entry、新map_collision、专属unit及本文。没有改web、构建工具、公共合同、共享资源cache、凭据、journal或其他agent的tests；没有SQL、SSH、实服、进程控制或游戏动作。root仍需集成 T329、启用正常四图生成并验证实际移动反馈、刷新和重连恢复。当前 scope 明确仅 static_regions_and_observed_npc_primary，缺全部实体次计数和完整同步完成证明，不称完整碰撞/完整原版复现已经完成。

## 主 agent 集成
生产已逐段主审并集成cd7f916；T329已集成61b1958。主库现有四图新metadata缓存环境下，默认2765 Python/74.731秒及全部配置JS退出0，无资源跳过，var/t328-330-integrated-default-01.log。四个旧synthetic NPC fixture补足原专属byte到16B；未放宽parser、未更改真实包。新网关尚未加载，实服由T330继续。
