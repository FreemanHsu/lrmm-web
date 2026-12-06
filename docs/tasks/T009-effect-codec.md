# T009 · es017效果解码与精确参考混合

状态：实施中；隔离worktree /Users/jun/.codex/worktrees/t009-effect-codec/lrmm-web；共同提交688a40c；分支codex/t009-effect-codec。
必读 docs/CONTRACTS.md、docs/research/effect-format.md、docs/evidence/t008-effect-offline.json、tools/research_effect.py、tools/ina.py。

目标：把已验证es017格式变成严格可复用的解析模块与生成工具，支持后续网页接入，不猜原版未知时序/555显示支路。
文件归属：tools/effect.py、tools/build_effect.py、tests/unit/test_effect.py、tests/assets/test_effect.py、docs/tasks/T009-effect-delivery.md。如需更改tools/ina.py先提出，由主agent决定；不得改其余公共文件/网页/网关/主缓存/旧项目。原资源只读，生成物仅自己worktree/var/effect-build。无实服操作权。

接口建议（落实现前消息确认最终接口）：
- decode_effect_an(data:bytes)->dict，包含frames，每frame x,y,width,height,records,pixels（明确字段，可用每像素[x,y,keep,rgb555]数组，保留skip无写语义）、source_offset和source hashes；严格界限/无跨行/记录数/尺寸/keep和颜色范围，不接受未知混合AN标记。
- blend_rgb565(source_rgb555,keep,destination565)->int，精确按报告整数公式，拒绝不支持keep；不猜555支路。
- parse_effect_ina(path) 保留普通严格parse_ina，只对白名单SHA的es017尾部000000采用显式兼容。若parse_ina无法从bytes读取，可限定新内部结构解析并与已有schema兼容，避免临时裁掉任意尾部。优先提议最小纯函数parse_ina_bytes拆分再由主agent批准范围。
- build_effect CLI --client-root --output-dir，导出原始像素贡献/keep与动作元数据（含logic步、80步/20帧、缺失action1 no-op），另生成明确标记为RGB565参考的预览接触表。不要写死毫秒频率。

测试：人工构造有效/截断/越界/行数/记录数/错误标记；known color example 0xe75d；keep29黑色会压暗、skip不动；全20帧逐像素流哈希与T008独立报告吻合；INA只允许白名单尾部；原普通解析器测试不回退。不要从被测实现反算expected，不只测试happy path。交付本地提交、运行命令、参考图和已知边界。主agent审查后顺序集成，子任务完成只待验收。
