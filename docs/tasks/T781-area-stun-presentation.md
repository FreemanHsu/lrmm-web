# T781 · 多目标群体眩晕原成功表现

任务：按CONTRACTS最新T780–T781固定schema/API实现web/area-stun-presentation.js与tests/js/area-stun-presentation.test.js，更新本task。基线由root给出。必读T779研究/evidence、web/monster-stun-presentation.js、相邻单体与低级火球JS测试；业务真实MP/95/45已在T774通过，不能重做协议、UI、会话或原理研究。

必须保留多实例、95行序、每行完整key/resource/generation/actor、请求/context隔离、中心单独pass4、850ms→3900ms链/前11步隐藏、每对象92/93各实际创建一次、pass4双timer1000ms；声音迟到清理/销毁。严格固定包校验，行14/未知/空名单/未归属不伪装成功。不要伪造monster_stun操作喂旧类，不修改旧类或渲染主文件。root负责index/world-player/build脚本及共享缓存接线。

独立worktree，禁止读取私密配置/联网/实服/API/SQL/Chrome/进程控制或修改其它文件。T780并行生成包，先用明确合成fixture验证生命周期（注明不是资源通过），可通过环境变量读取root稍后提供的真实pack；不能把缺缓存判为回归或生成伪原图。完成标准：可审查提交，关键多目标/两pass/音频/代际/空名单测试与未验证边界，完成后停止。

## 交付 · 2026-12-09

已实现 `web/area-stun-presentation.js` 与 `tests/js/area-stun-presentation.test.js`，共同基线 `d6692d84310430e0df0e37a1c6e5794c836a29f7`。只改本任务三个授权文件；旧单体类、协议、主渲染文件及共享缓存均未修改。无私密配置、联网、实服/API/SQL/Chrome或进程操作。

- 固定13个原源hash、三效果原脚本/步序/隐藏位/尺寸锚点及声音元数据；保留ef411完整711×517帧、稀疏RGB555贡献＋RGB565背景OR/u16路径。
- `instances`为可读Array，各项含`requestId/started/tick/target/effects/successorCreated/lastTargetCheck`；target冻结`key/resource/entry_generation/actor`。effects含`pack/createdTick/step/completed/completedTick/removed`；中心初始ef150、ef411，ef161在实际完成检查后追加。调用方按`effect.pack.resource/pass`识别槽，不假定中心数组索引1是后继。
- 按95行序建立独立目标实例；只当前confirmed11/lv1、MP＋area观察、总1及逐行1。中心仅完整身份匹配的已支持行创建pass4；空/14/未归属不创建、也不在对象后来出现时补播。未知或重复行整收据拒绝。不同请求实例共存，同请求去重；同key歧义binding不选任一对象。
- pass1每2tick一步，850ms后实际targetCompletedCheck创建ef161，前11步隐藏，3900ms完成；中心pass4每tick一步，1000ms完成。完成当tick保留归0帧，下个实际目标检查移除；draw只推进有限帧、不创建后继、不播音。长暂停后的后继从恢复时实际创建，不补历史声音。
- 每对象每实际声音槽各创建一次；失效目标仅清自己实例/声音，新context/reset/destroy清全部。pending音频在其效果到期后失效，迟到playing/promise不复活；声音默认关闭、后开不补播。45与finite动画互不控制，未写HP/MP/权威状态或发送请求。caster沿最后可支持行方向和750ms有限action3。

### 验证

环境Node `v24.15.0`。最终测试：

```sh
AREA_STUN_PACK_DIR=/Users/jun/.codex/worktrees/t780/lrmm-web/var/t780-build/delivery node tests/js/area-stun-presentation.test.js
node tests/js/test_monster_stun_presentation.js
node tests/js/test_area_stun_ui.js
```

结果：T781 **13组通过**（12组合成fixture生命周期/边界＋1组实际构建包验证）；相邻单体11组、群体UI37项通过。无全套重复验证。

合成fixture明确使用原元数据＋人为两像素/帧，只证明生命周期/混合/身份保护，**不称原资源通过**。可选`AREA_STUN_PACK_DIR`实包检查读取T780交付包与manifest，逐文件SHA核对，再将全部37帧/669944原解码稀疏像素经生产draw绘制，对独立整数OR/u16公式逐像素核对；完整宽帧与alpha均保留。该检查不重新解析AN或代替T780原解码独立oracle。未传环境变量明确输出仅合成检查、不将缺缓存判回归。

本次所读包`area-stun-assets.js` SHA256：`cd1fc88b72b481e9bd92ff4d9917e9d3f5904150075944ddf06595a94d00f50a`；manifest：`a8c6efe2ce00dfd7223610e27c767ed90adbc550239df499ab3223cf659e51d4`。T781无独有var产物，复跑只需本测试及T780归档包；root归档T780产物后可安全清理本任务树。

### 边界与交接

root负责正常页接线、实际原包部署、draw4地面/逐实体draw1及浏览器验收；本任务没有浏览器/实服通过结论。原Windows相位、听测、多目标混音、行14抵挡ef308、旧效果槽覆盖与目标受击姿态仍未验。不重复T774经济/MP/95/45实服证据，不将静态finite时长当服务器状态期限。交付可审查提交后停止，待root集成与有限验收。
