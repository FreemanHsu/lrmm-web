# T064 · 固定自疗视觉与声音静态研究交付

2026-12-07；研究基线 `c100530`。状态：**有限研究完成，待主 agent 主审；未实施生产表现，未提交。** 本轮只写本单、`docs/research/selfheal-visual.md`、`tools/research_selfheal_visual.py`。

## 交付结果

- 本人99(1)直接进入角色表现`41aa80`，不等own9A；远端9A查可见caster后调用同函数。skill6/lv5→spl154，默认单次效果分支。拒绝2/4/6不走该成功表现。
- 自疗目标与caster重合，方向计算结果0；actor姿态3对应原INA action3。type0默认20步750ms，逐步50/25ms，沿当前衣服/武器/身体颜色组合；另三个type只读时间线不是扩展支持。
- spl154唯一active槽：trigger1、attach target、action0、speed2、资源140、sound95。`ef140.ina`42步21图，无INA声音事件；完整42步名义2100ms，但原timer在step41即2050ms标完成/归零，下一tick删，可能存在末尾frame0绘制窗口，Windows实际呈现未测量。
- 原`ef140.an`全21帧marked565，183322写像素，无任何最大背景溢出。24332个keep30/color0必须仍写`dest & 0xffdf`，不是透明。当前es017 strict decoder拒绝它，后续应建立独立窄profile；没有改生产parser或生成缓存。
- 音效95=原`data/effect/0095.wav`，约2.239274秒。Sound.sct行84的第二列95用于slot和文件；不是第95行121。音效在效果创建触发一次，受原开关/音量/通道限制；未试听或测Windows音频时序。
- 首行第12字段65已定位script+30 u16，业务名仍未知，不据此推MP。服务器HP/MP权威性、现有三证确认/epoch/幂等不变。

## 验证

- `python3 -B tools/research_selfheal_visual.py`：PASS；48个机器码/数据窗口SHA、固定映射/时间线、992通道算术与keep30低绿位短矢量。
- `--full-source --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端'`：PASS；原EXE和10个原资源共11个SHA、全部窗口、全部ef140像素、4套action3、固定SCT行、原WAV格式匹配。
- 仅静态读文件，T063实服租约未触碰；无网络、游戏连接、SQL、控制台、重启、Windows执行、浏览器或生产缓存写入。没有运行默认全项目测试，因为本任务没有运行时代码变更。
- 归档保留原字节，已标注旧线性反汇编404090/41bd90/436160入口错位，不能按错误文本推理。

## 下一有限实施

先审核独立ef140精确资源profile（包括keep30和锚点）、当前组合avatar/action3、一次性confirmed视觉事件与0095.wav音频资源，再做离线/浏览器验证。不要用动画决定HP/MP，满HP成功仍应播；旧epoch、重复终态、明确拒绝和不完整确认不得播假成功。末帧清理、Windows实际时序/像素/音频、RGB555模式仍未验证，不标技能表现已完成。

主agent通读前段映射/原分支/时序和keep30循环；默认及full-source复跑通过48窗口、11源hash、183322像素/4动作/0095.wav。后续应独立profile构建，不放宽es017旧profile、不把keep30当透明。
