# T010 · 角色效果调度与显示条件

状态：待验收；基线688a40c；只读研究，指定文件共享不冲突。2026-12-06完成有限研究，未提交。
必读docs/CONTRACTS.md、docs/research/effect-format.md、docs/research/appearance-mapping.md、原研究路径和EXE指纹。
目标：从0x478e65附近共享效果计数器更新追溯调用者/定时频率，从0x419413对象byte+0x268追溯赋值及作用条件；另外如有限证据可解释record[24:26]颜色字段8569的0x19f6888/0x19f6898绘制表，优先前两项，不扩成全人物研究。需准确定位、明确静态推测/运行未测。不能看到25ms主tick就假定效果也是25ms。
写入仅docs/research/effect-timing.md、docs/tasks/T010-effect-timing.md、必要tools/research_effect_timing.py；不改解析器/前端/缓存/旧项目，不联网或启原客户端。可复验摘录/原字节哈希必须落盘，勿依赖/tmp结果。交付可直接决定渲染计时及可见条件的有限契约，未知就明确，不编造。研究待验收，不提交不切分支。

交付：`docs/research/effect-timing.md`及`tools/research_effect_timing.py`。静态调用链闭合40Hz配置→累计补步→场景虚表+8→共享效果更新；es017为25ms/步、100ms/帧、2000ms/轮。+0x268构造为0；姿态0/5/8分别写0/1/2，其他姿态保留；效果只允许0/2，隐藏不暂停共享时钟。补充RGB565普通本体染色8569=(8,11,25)，按源低5位强度乘色/31。

验证：指定只读命令exit0，21个EXE原字节窗口固定SHA、PE导入表GetTickCount、直接call/虚表关联、INA帧引用、1024组染色算式均通过；关键原hex、窗口哈希和地址解释已落盘。未做原客户端运行/视觉测量、生产实现或实服操作；未建立全部服务器status→本地姿态协议映射，不得直接等同这两种状态。
