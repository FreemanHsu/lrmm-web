# T1454 技能7lv1原表现有限独审

范围仅T1452冻结候选与root公共接线草稿，未改公共源、未浏览器/网络/SQL/游戏。7项原候选JS测试通过；四个独立纯组合检查通过；另复现一个迟到音频边界，root已明确采纳窄修。此报告不是修后公共实现、正常浏览器或Windows实际验收。

## 已核接口与原证

冻结presentation `94b3fe8448ff30d674ca4d2d8103275d9b26494cfa44adebf6ab1796979fc7e7`，builder `de1de2a127f9fe46a6304b1e4ee76a6faff51de6f5db95fbabed30f81708dd58`，pack `2f437fc4e8e9b0fc620b3afc88ea8a6d12f83a511891b306691fd08ca0b88cb2`。其余所读源/接线草稿逐SHA见candidate-reviewed-sha.json，准备阶段源见preparation-sha.json；不以可能随后变化的公共源替代这些版本。

完整读候选与生成器、既有owner-speed/haste/counter/evasion参考、root world-player/index/browser草稿及本批dispatch/resource/script证据。源证明确7lv1→spl160、唯一ef180/96创建；30原INA/AN帧、159674标记像素、pass1/attach2、type0 action3方向0，WAV96为22050Hz/2ch/16bit/27917frames。候选固定源SHA、完整slot、帧边界/EOF、声音字段与这些证据一致；没有扩大其它等级、失败14或复刻其它技能双创建。未重新全量反汇编或声称独立Windows听觉对照。

- 只消费当前world/epoch/SSE generation/真实entry_generation、本人self_effect7lv1 confirmed及MP/99/45三证；cost10/effect5；当前完整effect5同引用；history/HTTP/snapshot/prior/重复/缺证/死亡拒绝。terminal快照登记seen不播放。
- root currentShieldBinding明确使用healContext.entry_generation；独立VM执行该真实函数证实45而非epoch874，且可接受对应收据。此处没有沿旧speed/haste名为entry_generation却填epoch的接口。
- 显式step25ms接入正常loop和advance两路径；draw不推进tick。原帧tick57仍frame28、58完成转frame0、59移除；人物姿态750ms结束。原有限动画与服务器3300ms效果生命周期分离，45end不重播或提前终止动画。
- root接线包含唯一7分支、after-body绘制、pose链、cancelPose、全部hydrate/phase/map/pagehide reset、声音设置；死亡即时reset并有retain兜底。移动取消姿态，保留有限粒子；不写HP/MP/技能/effect、不发送请求。

## 具体发现与root三项窄修

1. **生成器直接CLI路径**：候选直接import protocol，没有显式gateway路径。root已提出按工具自身ROOT/gateway补sys.path；不改共享decoder或依赖调用方PYTHONPATH。
2. **直接draw(dead)**：候选drawAfterBody只核identity，不自行retain；root正常绑定调用先retain可挡，但模块直接draw路径仍可能绘制dead。root已提出draw入口先retainActor(binding)，既清动画/音频也不推进tick。
3. **完成后迟到play**：独立probe从真实root binding启动，墙钟不前进而走59个合法逻辑步（正常页advance/单步可达），current已null；随后未playing的Audio.play Promise resolve，原_soundExpired只核墙钟1475ms，soundStates仍1且playing=true、pause0。见probe-02.log。root已明确采纳pending条件补`state.instance.tick>=59`；已playing原声不能因动画完成被截断。probe-01保留较早microtask采样（当时尚playing=false），02等待完整事件轮后确定playing=true，不覆盖原件。

root承诺直接draw死亡/逻辑完成迟play的窄回归及正常页验收；本agent未把该承诺记作已运行通过。无需修改旧其它表现或扩大新框架。

## 有限验证与边界

- author-js-01.log：原冻结candidate7项均通过，含实际874公开收据的离线输入；不等于重放游戏或新增实际施放。
- probe.js/probe-02.log：真实root currentShieldBinding；两次render各单次混合且tick0；死亡retain清理/迟play不复活；真实entry替换清空；以及上述确定音频完成反例。
- root browser.py仅静态读。其offline_page隔离、明确synthetic事件、600/1450/1475ms/取消/历史/死亡/pagehide均在限定范围，未由本agent运行。

原874实际confirmed及原run failed、T1444完成态恢复和SQL结果各自独立；本批候选验证不改它们，不证明真实减伤、其它级别/角色、Windows原版运行一致或活动宠生命修复。审查收束并停止；root负责三窄修后的实际集成与验收。
