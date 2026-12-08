# T776 · 群体昏迷正常操作组件

目标：已有正常I/目标/F1体系下新的11/lv1群体功能UI组件；必读CURRENT、CONTRACTS最后T774节（公共shape）、research/t773-area-stun-mechanism.md、web/monster-stun-ui.js及tests/js/test_monster_stun_ui.js。root独占公共index/world-player/quickbar/gameplay/transport；你只新AreaStunUI组件与独立DOM测试。

基于共同提交独立树，仅web/area-stun-ui.js、tests/js/test_area_stun_ui.js及本任务。面板prefix area-stun，元素需求在任务交付列明供root接；API方法按CONTRACTS，与旧MonsterStunUI同view风格。显示110MP/中心距4/原目标周围范围、共享6秒CD、原配置4.5秒但当前时效未知。每个结果展示服务器成功指示/抵挡/未归属，0对象单列；不把列表缺失当拒绝，不虚构伤害/原粒子或倒计时。不允许玩家选等级、坐标、目标数组；只能当前怪中心/有效已学11lv1能力。readonly未决/取消只限未发、迟HTTP/epoch/stream/事件ID、去重和共享锁防递归沿原入口。

独立合成DOM测试正常选择/取消0POST、单确认body、列表mixed/empty/unknown、同id换代/历史/迟请求、guard/释放。测试只验证组件，不称正常Chrome。无网络/实服/SQL/Chrome/配置/cache/原目录或控制进程权，不递归代理。交付提交、tests结果和未验证边界；停止待root集成验收。
