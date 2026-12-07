# T415 真实新手移动、战斗和成长；分配拒绝保留

source/loaded 7363922，2026-12-07 11:48:29–58 UTC，root独占专用slot2/1707120702，epoch61。8次正常画布短段移动/真实75、1次普通攻击/1次停止，resource2/lv1怪真实死亡；B8连续lv2–6，自由点0→25，B6经验700，46 SP0→5，BE GP0→12000；无拾取、奖励、宠物、GM或DB写入。T410所选初始资产正常重登一致。八段位置以latest为准，不把player.cell入图值当当前坐标。

随后正常Y力量分配HTTP409，**零BB发送、无成长收据、点数仍25**。growth会话复用equipment_ready的静止位置证明门禁，而普攻会把motion_attack_tainted置位且正常停止不会清除；工具误以combat.target=null等同可分配。保留原failed，不将升级样本冒充加点成功。正常下线offline62/close61全部角色关闭，无自动重发。

末态lv6/HP22/22 MP15/15 GP12000/SP5/free25，四属性6/5/5/5，背包装备宠物技能任务空。latest cell69,136/target68,135但position_valid=false，角色状态通知停在68,135；保存坐标须重登确认。T399确认BB无位置参数/原版位置前置；root后续解耦与加点无关的位置要求，保留完整资产/活着/无战斗未决约束，再必要重登验证保存及一次BB。无加点消费/SQL持久化证据。

原report SHA256 `f48a431c4a6c76d6d067cca9a6a82afeeb26750449bb4d3cb9ad031e19accdb8`。source 169份及HTTP静态64份hash已核；唯一地图截图为到达后战斗前，不是升级后角色展示。完整公共状态、正常请求、事件与计数保留。
