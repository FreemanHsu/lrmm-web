# T008 · es017效果资源格式调查

状态：待验收；基线9772a90；只读研究，共享主仓库指定输出，无代码并行改动。
必读 docs/CONTRACTS.md、docs/research/appearance-mapping.md、tools/research_appearance.py、tools/decode.py、tools/ina.py。
目标：查明当前真实外观效果 es017 的 AN 帧标记0x7531、INA尾部3个零及原版双绘制调用action0/1含义；提供能实现解析的精确字节布局/颜色/透明契约和原EXE位置。不可仅忽略尾部或凭样图猜编码。原client-root见研究报告；旧研究反汇编只读。
修改范围仅 docs/research/effect-format.md、docs/tasks/T008-effect-format.md、必要只读 tools/research_effect.py；禁止改现有解析器、缓存、主实现、原项目。输出必须包含来源哈希、边界/大小计算和至少一帧精确结构验证；不要求全效果资源一次穷尽。不能确认的项明确未知。无实服操作权，禁止网络登录/角色操作。研究交付待验收，由主agent或下一隔离实现任务落地；不提交、不切分支。

2026-12-06交付：docs/research/effect-format.md 与标准库只读验证器 tools/research_effect.py。确认0x7531额外帧头、3字节像素、RGB565支路整数混合；20帧/101649像素与331695字节全边界闭合。INA声明消费6416/文件6419，原EXE直接关闭，三零不是action1；缺失action1原版no-op，action0先于人物主体。验证器exit0，包含9处原PE字节锚点与4份来源SHA-256。保留RGB555分支机器码差异、实际刷新频率与视觉验收未知。未改解析器、未写缓存、未联网/操作角色、未提交或切分支。

主agent审查：已核对限定研究/复核交付与相关代码/证据；研究交付接受，功能实现/实服覆盖仍以FEATURES及对应实施任务为准，不把研究通过视为功能完成。
