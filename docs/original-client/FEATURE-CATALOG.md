# 从玩家操作查到证据

下列五张 UTF-8 制表符表是唯一功能记录。网页编号加 WEB，研究号加 OC。表内省略前缀。按号、中文名、原版入口、网页模块或验收词检索。

```sh
python3 -B docs/original-client/tools/verify.py --find 商店
rg '^W(0[1-9]|3[1-6])\b' docs/original-client/systems/world.tsv
```

|研究号|玩家入口、动作或可观察结果|进一步复核|
|---|---|---|
|[L01–10、V01–16](systems/session.tsv)|启动、选服、选角、创建、入图与退出、异常、改名。常驻画面、动作、声音与切图|[环境](ENVIRONMENT.md) · [布局](UI-LAYOUT.md) · [声画](VISUAL-AUDIO.md)|
|[I01–27](systems/interface.tsv)|底栏、面板、偏好、帮助、教程、公告|[窗口和按钮](systems/interface.md) · [两套键位](CONTROLS.md)|
|I28–67|其他玩家、聊天、表情、命令、好友与队伍|[帮助节点](resources/interface-help.tsv) · [控件](resources/interface-controls.tsv)|
|I68–112|公会申请和管理、会标、攻城、领地、节日与活动|[窗口](resources/interface-panels.tsv) · [界面证据](systems/interface.md)|
|[W01–22](systems/world.tsv)|M 全图、N 小地图、点击、选路、分队、镜头和遮挡|[地图并集](resources/world-maps.tsv) · [区域](resources/world-regions.tsv) · [地标](resources/world-tips.tsv)|
|W23–39|步行换图、传送、复活点、NPC 对话与服务|[历史实测](INTERACTION.md) · [出口](resources/world-gates.tsv) · [NPC](resources/world-npcs.tsv)|
|W40–58|Q、两类任务、任务物品与对话链、筛选和奖励|[世界研究](systems/world.md) · [任务图冲突](systems/quest-cards.md) · [任务](resources/world-quests.tsv) · [说明图](resources/world-quest-art.tsv)|
|[B01–32](systems/actors.tsv)|主宠选择、普通战斗、死亡、经验及属性|[角色与宠物](systems/actors.md) · [动作](resources/motion.tsv)|
|B33–76|技能面板、学习、升级、绑定、目标、冷却及各技能|[技能](resources/actors-skills.tsv) · [等级和槽](resources/actors-slots.tsv)|
|B77–116|核心、宠物召回与培养、复活、宠物装备、合成与技巧|[怪物](resources/actors-monsters.tsv) · [配方候选](resources/actors-mix.tsv) · [网页样本](resources/actors-web-pairs.tsv)|
|[K01 起](systems/economy.tsv)|背包、地面物、消耗、装备、制作、仓库、GP、商人、玩家交易和特殊物品|[交易与经济](systems/economy.md) · [全物品](resources/items.tsv) · [关联物品](resources/actors-items.tsv)|

## 计数与归属

一行是可单独复核的操作、条件分支或表现样本。由 verify.py 动态汇总。行数不等于系统数、已实现数或实测数。交叉归属按下表读，统计玩家流程时按目的合并。

|同一次操作|分开核什么|
|---|---|
|I02、B01、V01|状态位入口、经验含义、画面位置|
|B08、W16 和 B10、W19|框选与单选有效性，随后只让选中者移动|
|W15、B09、V04|寻路前驱格、跟随关系、相机与时序|
|W32–36、V02、V12|对话、画面、关闭音|
|K08、B78、V09、V13|普通掉落、核心、掉落通知、本人入袋|
|K28、B96–97|仓库视角和宠物生命周期|
|K22、W29 和 B23–26、W28–30|道具及死亡资格、落点和场景恢复|

表中未提及的声音、异常分支和保存不能默认通过。状态与证据分开看[判定规则](METHODOLOGY.md)。
