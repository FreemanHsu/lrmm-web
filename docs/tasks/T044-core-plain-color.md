# T044 · 普通核心原色输出研究交付

状态：有限静态研究与离线复验完成，待主 agent 实现/验收。2026-12-06，基线 `fe51664d122b35da3218701ea823dbc9c11d8f5f`。只写 `docs/research/core-plain-color.md`、`tools/research_core_plain_color.py`、本文；不提交、不改生产代码/缓存，无联网/角色/进程/UI/实服探针访问。

结论：地面普通INA、口袋直接blit、fi肖像无tint均先使用AN加载后的像素。加载器 `0x45ac19`按标志`0x19f6638`分流；565普通转换 `0x454ca0`为 `((sourceWord&0x7fe0)<<1)|(sourceWord&31)`，丢弃源bit15，G6=G5×2且最低位0；555保留word。地面`0x455070`与UI`0x457150`直接复制，没有黑色/紫色颜色键。透明由RLE结构决定，run内0和ffff是不透明像素。

因此当前T040无tint直接画RGB555预览PNG不能满足已选择的RGB565输出模式。准确契约、JS参考、固定向量和完整限定见[研究报告](../research/core-plain-color.md)。例如源白7fff→565 ffdf→项目floor展开[255,250,255]，不应擅自补绿色最低位。

永久归档：14段代码1828字节、反汇编/窗口SHA、6源文件完整SHA、24个it001+6个fi001的原头/payload SHA/转换后SHA与统计；无需/tmp。标准库工具无配置/应用导入、无写文件副作用。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_plain_color.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_plain_color.py --full-source
```

两模式exit0：全部65536word、固定8组色值、带透明/黑/bit15/ffff上下文的合成RLE通过；full-source另严格重放6源SHA与14窗口原字节、30帧逐像素转换和alpha。30帧共22988不透明像素，其中16779像素的项目8位555/565展开不同；it001含2699不透明黑。真实所选帧bit15全0，其边界由机器码与合成验证覆盖。

未执行原EXE/Windows画面对照；8位floor展开是项目约定，非显卡测量；具体Windows会话采用哪种表面格式未知。生产实现、两模式消费者验证及浏览器验收归主agent。
