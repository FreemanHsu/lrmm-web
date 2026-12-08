# T753 · 目标技能等级族正常UI组件

状态待分派；与T752/T754共同基线（生产8678c85）。独立codex/t753-target-skill-family-ui，树/Users/jun/.codex/worktrees/t753/lrmm-web。目标：现有FireballUI与MonsterStunUI按主人真实已学级及当前可信capability支持8lv1..5/4lv1..6；同正常I面板选择、预览/取消/确认、权威结果/历史。不是任意技能编辑器或选择较低等级施法。

必读CURRENT/CONTRACTS、T749研究、T752公共profile约定、新t752当前11行证据；两个原UI及相关JS测试、已有T725/T740正常接线。API/body/receipt字段保持原shape，level/cost/CD/持续说明由严格已核profile匹配当前已学级；未知/bool/level0/越界/配置漂移拒绝。预览冻结本人技能和当前target所有权；升级、源world/epoch/stream/代际变化使预览失效；提交后旧结果依原冻结级，不能改级消费或重发。旧最高级视觉独立，不因组件扩级误播lv5火球/6级昏迷效果。只真实权威receipt，HTTP不认成功，snapshot/history不放动画。

独占web/fireball-ui.js、web/monster-stun-ui.js、对应tests/js和本任务单。禁止index/world-player/quickbar/其它UI、gateway、tools、配置缓存、总文档。root持有正常页与快捷栏改标题/门禁接线；请交付必要公开读取方法/原DOM变化建议，尽量保持现有ID/构造器不变。T752后端并行，现有shape一致；需要任何新字段先报root。

离线测试覆盖11级正常精确body/MP/cost显示、级别变化失效、跨级receipt、旧HTTP/SSE/stream、明确拒绝/不明锁、cancel0POST、共享门禁及原最高级专项；无真实后端/Chrome/SQL/网络/账号/游戏/服务/共享缓存/旧目录写入。只跑相关Node，无全默认。

交付单提交、测试结果、root接线说明、未验边界/独有var清单并停止树；待root验收，不宣称实服/Windows完成。
