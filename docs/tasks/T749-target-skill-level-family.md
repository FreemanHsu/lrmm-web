# T749 · 目标技能等级族有界差异调查

状态：有界研究完成、停止交付root；新增产品实现及低级实服尚未验收。共同冻结基线d5d7310；root正在T747实服前回归，禁止触碰公共代码/缓存或游戏操作。目标是让当前固定火球8lv5、昏迷4lv6向原版同族等级扩展，复用已有目标/共享发送/恢复；仅找阻碍参数化的具体差异，不重新盘点全技能或重证现有等级。

必读CURRENT、CONTRACTS技能/目标约定、T683机制目录、T723/T724/T725/T735/T736/T737相关任务和现有gateway火球/昏迷codec/配置/会话及原证工具。先以rg定位存在路径，不猜旧地址。输入d5d7310主库与只读原资料；输出docs/research/t749-target-skill-level-family.md及本任务单，允许独有var/t749，不改任何其它文件，不需实现工作树。主库该两文件由代理独占，root不编辑至交付。

交付精确8/4等级范围、原表字段与施法/99/45/MP/目标/视觉行为差异、当前已有可信配置提供机制、可复用接口及需要root协调的最小变更。证据必须有可复现源路径/hash/锚点；当前部署值若未经核查明列未核，不自行联网/SQL。优先重用既有提取样本与工具，只补缺的具体字段。不能凭类似技能泛化伤害/概率/结束；不能把离线模型当实服。提出一批可实现范围和真实验证所需前置，不要求每个编号另立长期任务。

禁止网络/API/账号/游戏/SQL/浏览器/进程控制/配置秘密/共享缓存/旧目录写入；无GM/概率修改。只读代码与静态研究、必要离线小探针可用。交付两文档、最小可复现材料/未验边界/独有var清单后停止；不提交公共主库、不扩散长期子任务。root负责实际代码/接口及验收。

## 交付 · 2026-12-09

报告 `docs/research/t749-target-skill-level-family.md`已完成。范围8lv1..5、4lv1..6，共11行MP/SP/持续/共享CD/原offset；4冷却不单调。98不带level，必须真实已学等级＋可信profile，不能最高级角色伪填低级expected。

沿现有两个内部provider读取点扩展level→已核配置，保留API、共享pending/锁/恢复；当前仅固定8lv5/4lv6，不把自用1/2/3/7 provider误当已有全族。报告逐文件列出session PROFILE/已学与expected等级、纯意图MP/level/cost、fireball codec/capture/事件、monster observe_success及UI能力/收据/预览硬编码。8读成功99伤害、4始终不读尾且45按skill结束，语义不合并。

新等级部署值未核，T726/T739最高级配置与T728/T742实服证据复用，未重测。火球三组视觉仅列原SCT/创建差异，保留lv5表现守卫，不继续展开AN/INA。低级原动画、随机/覆盖/拒绝/未决边界均列欠项。

离线复现 `python3 -B var/t749/probe.py`成功核四原件及四表hash，提取11目标记录、2property、13SCT、6机器码窄窗。结果 `var/t749/source.json` SHA256 `50a4ce9c185731af066cb05b479c783b60adc7d7fdf5a9ec4e549c9e850ad5e8`。未跑生产全套，无新增产品测试或实际游戏操作。

过程两次旧文件名读取未命中后改真实路径；一次文档patch因精确旧行不匹配整体拒绝，无部分写入，随后修正。不据此派生产品缺陷。独有产物恰为本任务单、研究报告、`var/t749/probe.py`、`var/t749/source.json`；root先归档必要var。未提交、未建树/分支、未spawn，无进程/连接遗留，交付停止。

root已复核并将独有原材料归档docs/evidence/t749-original-source；独立重跑证据字节完全一致，SHA256 50a4ce9c185731af066cb05b479c783b60adc7d7fdf5a9ec4e549c9e850ad5e8。可复现工具已落tools/research_target_skill_levels.py或tools/research_stun_presentation.py；后者--output要求新var直系目录。仅原证有限验收，无产品或实服新声明。
