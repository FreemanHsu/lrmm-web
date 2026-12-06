# T007 · 已确证角色装备组合编译

状态：实施中；执行者：短期sub-agent，主agent集成和渲染验收。
工作树 /Users/jun/.codex/worktrees/t007-avatar/lrmm-web；基线9772a90；分支codex/t007-avatar。
必读 docs/CONTRACTS.md、docs/research/appearance-mapping.md、tools/research_appearance.py、tools/build_animations.py、tools/ina.py、tools/decode.py；原客户端资源只读。

目标：把T002确定的type0普通身体/武器动态层契约变成可重用编译器，生成当前实际装备组合的浏览器clips，不能把演示造型冒充真实装备。范围只type0/item_type1普通造型；未知变身/光效/坐骑明确unsupported。

独占修改：tools/build_avatar.py、tests/assets/test_avatar.py、docs/tasks/T007-avatar-delivery.md。不修改现有构建器、前端/网关/公共文档/缓存。输出一律放自己的worktree/var/avatar-build；可引用主仓库.venv与设置LRMM_CLIENT_ROOT、LRMM_CONFIG指向现有安全配置，不打印配置内容。主agent有唯一web缓存写权。

接口：CLI --client-root PATH --output-dir PATH --character-type 0 --weapon-item 9315 --armor-item 9001；读item.sct精确映射，不硬编码物品ID到资源。提供可import的 build_avatar(client_root, output_dir, character_type, weapon_item, armor_item)，输出dict。图集为 output-dir/atlas.png；元数据 output-dir/avatar.json，契约与INA_ANIMATIONS.actors.character的clips一致（action,direction,steps[tile,ms],duration_ms），附 atlas='appearance/<key>/atlas.png'可由主agent指定/重写、tile_width/height及anchor（避免固定160剪裁）。建议保持160x160 anchor80,120只在检查所有非透明像素不越界后，否则动态求统一边界并报告。key须由类型与资源决定（含武器/铠甲item ID可接受）。所有9动作8方向、图层排序/动态层timeline2和武器direction0层5其余层0均依T002。每步附refs和原偏移供审查。

输出必须有 source_sha256、supported/limitations（颜色8569未还原、光效17未还原、默认时序未攻速校准等）、layer_mapping。缺/不支持资源给明确错误，不用默认真实造型替换。

测试：原资源全引用/全部clips/方向层选择、图集非空、边界不裁切、同输入可重建一致、未支持类型显式拒绝。无需配置网络，缺原资源可skip并说明。生成接触表便于主agent查看，属于自己输出目录。提交指定文件，报告commit及产物位置，状态待验收。不实服操作、不改原项目、不修改同名全局缓存。

## 主agent验收
子任务5580038已审查并集成e188c9b。主agent增加可复现缓存索引、实际装备精确选择和可变图块渲染；固定160会裁掉左右各2像素，使用164×160/anchor82,120。缺失组合显示明确占位，不用演示形象冒充。
本次20资源测试（其中8外观）、72浏览器动作方向、精确装备匹配/异步失效/变量锚点JS通过。离线浏览器首次file://像素读取因canvas跨源污染失败，改用隔离回环静态服务器后通过，未放宽像素非空断言。
实服仅登录读取：type0、武器9315、铠甲9001与实际所绘图集相符；随后自有连接故障重登（epoch7→8），装备图集重新选取、角色位置/物品数量槽位不变；已正常下线。实际截图三宠同坐标会遮住部分本体，另附72组合接触表。
证据t007-avatar-{browser,live}.json及图片，含工作树指纹。原客户端同操作新截图对比未做；颜色8569、效果17、坐骑/变身/其他type/攻速仍未验收。状态：部分支持，不等于完整外观。
