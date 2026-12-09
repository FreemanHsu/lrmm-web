# T952 · 角色10束缚术正常页面

状态：有限前端实施与离线验证完成，待 root 公共接口审查及顺序集成。独占分支 `codex/t952-owner-bind-ui`，基线 `09e8a668`；不 push，保留工作树。已读 CURRENT、CONTRACTS 当前有效索引、T949 原证、T951 及 owner_bind profile/intent。

实现：在原 `MonsterTargetUI` 内显式固定4/9/10族，10五级独立列出 T949 MP40..80、距8、配置持续5500..7500ms、共享CD6000..8000ms。公开 `OwnerBindUI`、`ownerBindUI/ownerBindGate`、`owner-bind-*`；严格 `owner_bind_capability` 与本人完整唯一已学等级匹配才启用。缺 capability 不推定部署已核。只 POST `/api/skill/owner-bind`，精确 expected.skill10 与既有目标身份模型；收据 kind owner_bind/skill10 不接收4/9或额外伤害、攻速字段。

正常技能面板增加束缚术预览/取消/确认，I/F1及拖入快捷栏沿现有机制。world-player 接 sync/event/clear/title/paint、各竞争门、移动阻断及 beforePost 的独占 endpoint。LiveConnection 的通用 skill_operation/skills_state/entity 分发足够，无需修改。4/9/10观察数组只准这三个数值、唯一且互不相交；每个面板只显示自身观察，保持 complete=false，不按名义时间本地清除。

root同意的有限修复：基线技能9未接技能面板关闭取消。world-player 包装原 onClose，保留原回调及 this 后追加9/10.cancel；只清未发预览，已发 flight 与等待收据保持。没有扩学习入口、修改静止规则、模拟 HP/MP/攻击速度、借播4/9效果或添加新特效。

验证：全部合成 DOM/mock transport、无浏览器或服务连接。`var/t952/results-03.json` 为10个脚本退出码，全部0；`validation.json` 保存当前代码、原证及日志 SHA256。

- `test_owner_bind_ui.js`：10组生产构造器/页面接线验证。含真实 I/F1 回调、HTML ID、关闭4/9/10预览与保留9/10 flight、缺 capability/未学/重复/不完整、静止位置与距离、27种三技能观察组合、非法观察、竞争门/POST/移动、精确10收据、未知0/9/14/255单次同步、换代及迟到响应。
- `test_target_skill_family_ui.js`：53组，通过直接读取T949原证独立验证10五级成本、等级变更、capability事件、收据冻结与恢复。保留4/8/9原测试。
- 原9 UI 12组、原4 UI 31组、原4生产集成6组全部通过。生产集成文件仅导出合成夹具供新测试复用，直接运行仍运行原6组，sync补9/10。
- 快捷栏 UI、集成（4/8/9/10共21等级）、宠目标快捷栏8组、LiveConnection与硬刷新19组回归通过。
- 修改 JS 的 `node --check` 和 `git diff --check` 通过。

首次新专项两轮失败均为测试断言：完整9合成收据会合法更新9自己的历史，不能断言为null；换代测试的phase事件ID低于新snapshot水位会被正常忽略。已分别改为验证10收据不改变此前9历史、采用新鲜phase ID；原 `bind-ui-01.log`、`owner_bind_ui-02.log` 与所有其余日志均保留，没有抹去失败。

边界：未跑全量套件，未做网络/API/实服/SQL/Chrome/凭据/本地配置/共享缓存操作。网关接线、部署许可、学习/分配、真实MP+99/45、攻击节奏、拒绝与恢复实证、原190..194特效与Windows对照均由 root 后续验收。旧独立NPC/经济/宠UI按钮的局部busy文案沿9行为，实际提交由共享beforePost阻断；本任务没有扩大修改这些组件。合成验证不代表技能10已实服可用。
