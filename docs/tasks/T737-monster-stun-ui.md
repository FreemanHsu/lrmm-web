# T737 · 怪物昏迷正常选择界面组件

独立基线见worktree提交；必读T734修正版、T736公共纯模型接口、CONTRACTS、web/fireball-ui.js及其tests。原4lv6怪物：90MP、距离8、共享CD6500ms、配置持续5500ms，成功MP+99双证，结束45，不从本地到期判断结束。

仅实现web/monster-stun-ui.js与tests/js/test_monster_stun_ui.js和本task（新web白名单如必要可专属加.gitignore，root会顺序集成），不修改index/world-player/quickbar/shared modules/gateway/public docs。root后续接线。构造window.MonsterStunUI({live,getTarget,monsterStunGate})与FireballUI同clear/sync/event/paint/select/cancel/busy/confirm接口。DOM前缀monster-stun-，target/select/confirm/cancel/preview/status及state。capability来自snapshot.monster_stun_capability，固定{skill:4,level:6,target:'monster',mp_cost:90,max_distance:8,cooldown_ms:6500,duration_ms:5500}。POST唯一/api/skill/monster-stun，body {epoch,request_id,expected:{skill:4,level:6,mp},target:{key,resource,entry_generation}}，当前正常gameplay目标；取消零请求，HTTP不是ACK。

public receipt沿Fireball字段但kind monster_stun、无damage/value、cost90。entity.skill_observations={epoch,target,complete:false,active_skills:[4],ended_skills:[],sequence}；未知或无字段仅未观察/未知，不能显示无状态；4已active显示等待服务器结束；ended4显示已观察结束但其他状态未知。本地时间不清状态，不修改world/HP/MP，不自造停止动作、不发目标选择请求。目标死亡/离开/换代保留原只读receipt，旧epoch/快照/迟到HTTP与事件隔离，pending/未决仅同步不重发；原角色静止/目标6A/B静态例外沿火球。

离线测试正常入口、失败/未决/冲突/取消/断线/旧请求/同代死亡、新代不承旧状态、观察未知与服务器结束及重复、MP自然增长；无网络/API/Chrome/账号/cache/实服操作，不spawn。交付本地commit/测试/未验证边界后停止，root负责HTML/共享gate/快栏/浏览器/实服及最终验收。
