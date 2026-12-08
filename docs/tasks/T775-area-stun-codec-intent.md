# T775 · 固定区域昏迷codec与纯意图

目标：T773/T774足够证据后立即实施11/lv1新机制；必读CURRENT、CONTRACTS最后T774节（接口权威）、research/t773-area-stun-mechanism.md及现monster_stun_intent/skill_cast/纯测试模式。root当前配置已确认110/4/4/20/4500/6000等20字段，可信profile已提供；原95与99机制不同。

基于root给定共同提交独立worktree；仅拥有gateway/area_skill.py、gateway/area_stun_intent.py、tests/unit/test_area_skill.py、tests/unit/test_area_stun_intent.py及本任务。不改共享skill_cast/capture/其他模型/profile，不提前接HTTP；发生契约必要调整发root。所有输入输出与边界按CONTRACTS。重点严格长度/13位源和目标/独立中心u16/重复result/值脱敏；共享seq、MP增长、双证任意先后、0对象、混1/14、未知与重复记录、99拒绝/99成功不误认、终态不补证、输入不变/深拷贝。必要有意义单元验证，不镜像实现。

无游戏/API/SQL/Chrome/配置/cache/原目录/进程控制权，不递归代理。忽略产物仅自己var/t775；交付提交、检查结果/限制和必要产物hash，本任务更新；完成停止待root审。纯与合成测试不是实服。

## 交付 · 2026-12-09

基于共同2d12e38，仅新增约定两个gateway文件、两个unit文件及更新本任务；接口未改变，results每行字面键为kind/id/raw_result（id13表示位宽，root已确认）。已实现固定11B请求、严格12+6N/完整u16计数、独立中心u16、源与行完整13位、重复result一致性检查及value专用脱敏capture（保持data/redactions形状）。未知结果和重复目标在codec中保留结构，不编造原协议禁止或100上限。

纯AreaStun按匹配本人source3/id、中心4/id、11/lv1、总1与相邻MP−110双证确认；自然增长更新MP基线。空列表/混1与14只确认施放已处理，逐行不继承总成功。未知总/行结果及同kind/id重复防御性unconfirmed并保留规范化列表；99(1)、0/9/未知结束未确认，2..8早拒绝，有MP或95先证时为conflict。全部通道共享序号，坏新输入原子，旧事件忽略，终态不补ACK，输入/输出深拷贝且任何value/附加target不进入纯收据。

相同95重复包幂等；pending阶段收到另一匹配95但列表改变时防御性unconfirmed，保留新列表诊断，因为95没有事务ID，不能拼接不同施放的证据。此保守边界已通知root，不声称原服正常会发送不同重复名单。代际、连接、投影及45均由会话/观察模型负责，本实现不造实体、不改状态槽/HP、不重发/退款。

### 检查

使用主库虚拟环境，在本树运行，均加-B且不依赖共享缓存：

- `/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_area*.py' -v`：21项通过，0.067s。含65535计数、全部u8结果、安全capture、13位源/目标、空/混合/重复/未知、双证顺序/自然增长、拒绝冲突、终态与隔离。
- 相邻`test_skill_cast.py`：20项通过，0.006s；`test_monster_stun_intent.py`：10项通过，0.018s。
- `git diff --check`通过；无实服/API/SQL/Chrome/配置/cache/共享文件修改，无新进程控制。首次sandbox拒绝向隔离树写入，随后仅对授权文件写入使用require_escalated成功；无auto-review拒绝或待授权事项。

均为纯/合成验证，不能替代真实95+MP、恢复与资产核对；真实随机、抵挡/空列表、多目标/边界/覆盖、Windows仍由主线欠项跟踪。未生成var或其它ignored独有产物；复现材料均在本提交内，不需额外归档。源SHA256：

- gateway/area_skill.py：15294c76d3b94bafd87eae31b6a342769a06c37e371f33ae53ac8f5d571af478
- gateway/area_stun_intent.py：aa2205d75e30a1d731e60aca786a79db236fc450964972e2fa551fc0191243a7
- tests/unit/test_area_skill.py：77e5e9e8b3ca0ec93210fcd23070a31c827ea491d1f9506c900cb16957238e18
- tests/unit/test_area_stun_intent.py：ad3e248e61fd2ccd1d5516b076da98a50c61fbd3531e66aa9cb3a30da3004cea

完成后停止使用本树，待root审查集成和里程碑安全清理，不自行清理或改主分支。
