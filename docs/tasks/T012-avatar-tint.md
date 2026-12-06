# T012 · 普通本体层RGB565染色

状态：实施中；隔离worktree /Users/jun/.codex/worktrees/t012-avatar-tint/lrmm-web；基线688a40c。必读主仓库docs/research/effect-timing.md第3节（当前未提交但只读）、docs/research/appearance-mapping.md、tools/build_avatar.py、tests/assets/test_avatar.py。

目标：仅将T010确证的RGB555颜色参数作用于普通身体动态层1，其他头发/脸/武器保持原像素。接口build_avatar(...,color=65535)增加可选末参；CLI --color默认65535。有效int0..65535，bool拒绝；65535原像素分支保持旧输出，其他值按每个原像素B5强度算tC*intensity//31并输出RGB565。PNG通道转换明确为R/B*255//31、绿色6bit值*255//63；不误当每通道分别相乘，不给整个人物全局滤镜。
颜色8569=(8,11,25)。普通AN有记录的黑色不能透明化，skip原alpha0保持透明。默认65535保留旧渲染精确行为/旧key以兼容缓存；实际染色key追加颜色值，元数据包含color及公式/显示格式局限。更新limitations仅移除已实现当前普通本体颜色一项，不宣称555模式/光效/坐骑还原。

独占修改：tools/build_avatar.py、tests/assets/test_avatar_tint.py、docs/tasks/T012-avatar-tint-delivery.md；可必要调整现有test_avatar.py但先消息。不改build_supported_avatars.py、前端、entry、ina、主缓存；主agent接字段和选择key。产物只worktree/var/avatar-build-tint；原资源只读。不实服、不用账号。
测试：独立计算全32强度至少几个具体RGB565色值，tint65535原像素byte一致、黑不透明/skip透明、仅layer1、镜像排序不变、color类型边界、真实8569组合全部72clips与裁切范围；生成接触表供主agent审查。新增测试不能只按被测实现生成期望。交付独立commit、结果和已知边界；待验收。
