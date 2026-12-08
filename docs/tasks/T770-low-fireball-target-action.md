# T770 · 低级火球目标受击动作有限核查

主线T769正常页面接入并行；本任务仅补一个具体未知点，不扩研全技能。基线cab4166，主树有root未提交接线，不能改或依赖它。输入：CONTRACTS末节、research/t766-fireball-level-presentation.md与证据JSON（按字段取）、tools/build_gameplay_assets.py、web/gameplay-ui.js及现419资源。确认现有导出是否已有完整action4，原state4时序/结束/拒绝state2/死亡仲裁，给出可直接实施的有限绑定方案与依据；无证据不猜。

仅允许新增docs/research/t770-low-fireball-target-action.md和更新本任务文件；无生产代码修改，不提交公共主树，root集成文件。可新增tools/research_low_fireball_target_action.py作为可复现只读工具及自己var/t770-research输出。禁止实服/API/SQL/Chrome/配置/共享缓存/原目录写入、进程控制、递归代理。原大JSON与PE只提有限窗口，不批量灌日志。

交付：素材实际可用范围、原行为已知/未知、文件hash和执行命令、最小接口建议；证据不足的动作边界明确保留。只进入待验收，完成即停止。

## 2026-12-09 交付（待root验收）

- 报告：`docs/research/t770-low-fireball-target-action.md`；可复跑只读工具：`tools/research_low_fireball_target_action.py`；自有输出：`var/t770-research/source.json`（25448 bytes，SHA256 ccad40c8237884f1f7de33820876dd52f348cd8b6899ab105c98b88d40c404be）。
- 现419已有完整8方向action4，12步/600ms；96导出步的原帧、镜像、锚点、尺寸和RGBA像素全部相等，12步事件均-1。现sprite只接纳action2是接线缺口，无需重导素材。
- 原state4每2×25ms推进一完整步，满12步回0；state2拒绝、2可抢占4、重复4重启、效果入口拒绝死亡。目标pose须独立于350/750ms命中粒子存活期；下一实施可仅支持419。
- `.venv/bin/python -B tools/research_low_fireball_target_action.py > var/t770-research/source.json`通过；系统Python无Pillow与普通AN头误假设已在研究工具内纠正并保留说明，不是产品失败。没有全默认/浏览器/实服复验。
- 全原state2生命周期、同tick原Windows相位、其它资源及真实低级施放继续欠项。未改公共生产代码/记录/配置/缓存，未提交、无任务树或进程；var可完整重建。已停止，等待root有限验收。

root已独立复跑全部96原步/像素与PE，输出SHA完全一致并归档t770-target-action-source.json；研究有限验收，实施T772，不代表实服或Windows通过。
