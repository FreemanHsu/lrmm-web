# T034 交付：原版核心与口袋图标

完成有限静态研究；未改共享代码/缓存，未联网、游戏操作、控制台或进程检查，未提交。任务基线27a79ff；共享工作继续推进，交付检查HEAD为51dbb582e5cc993b7628dad90d8ba0b391708418，不将其他任务文件计入本次交付。

新增且仅新增三份任务文件：

- `docs/research/core-icons.md`：资源映射、性别/variant分离、颜色规则、最小编译契约和缺失项。
- `tools/research_core_icons.py`：默认archive-only、显式full-source校验；永久内嵌20段1583字节机器码、反汇编、SCT/INA/AN证据。
- `docs/tasks/T034-core-icons-delivery.md`：本交付单。

独占可选参考图：`var/t034/core-icons-reference.png`，已检查。只展示经过证实的原始帧、无重采样，无动态/特殊着色，明确不是原版运行截图；没有生成假网页资源。

结果：

- 地面kind1：it001 action=`variant==0 ? 2 : 1`，step=race。543/419/420/1318/2034/2035的variant0帧为16/18/22/17/22/23，variant1为8/10/14/9/14/15。
- 口袋20格：it001 action0，帧为0/2/6/1/6/7；颜色另按variant、SCT列8和record91决定。
- 宠物详情头像：fi001 action0，帧为124/279/284/357/298/296，独立于mh动画。
- sex是67 record29；variant是record30。三只543的sex0/1/0不改变核心/头像帧。
- 2034/2035的SCT列8=817触发动态随机色或固定蓝色分支；普通variant1口袋/头像固定红色，但地面使用灰色action1原画。

验证：archive-only exit0；显式9文件full-source exit0；30个INA/AN引用、像素scanline边界、20段机器码及六条历史记录字段核对通过。full-source命令和全部SHA见研究报告。

未验收：实服新掉落/拾取、原版运行画面、网页图标接入、随机色时序、RGB565输出、性别徽标及variant/record91业务名称。本研究不干扰主agent当前自然核心测试租约，也不将静态PASS充作在线成功。
