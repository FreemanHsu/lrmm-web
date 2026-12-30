# 架构与数据流

浏览器从同一个 Go 进程取得页面、资源、HTTP API 和 SSE 事件。PostgreSQL 保存账号、角色和操作结果。默认开发服只监听本机，候选部署另有本机管理端口。

```mermaid
flowchart LR
  Browser[浏览器] -->|页面和资源| Site[httpapi.Site]
  Browser -->|JSON 命令| HTTP[httpapi]
  HTTP --> Session[session]
  Session -->|SSE 快照| Browser
  Session --> Domain[战斗、物品、宠物、任务和社交]
  Session --> Store[store]
  Store --> DB[(PostgreSQL)]
  Assets[本地素材构建] --> Site
  Catalog[发布目录与地图] --> Domain
```

## 页面与会话

1. [首页](../web/index.html) 声明样式和脚本顺序。[启动脚本](../web/src/main.js) 检查主机和端口，[页面控制器](../web/src/ui/entry.js) 负责登录、选角和建角。
2. [连接层](../web/src/core/connection.js) 获取配置、维护 SSE、同步快照并跟踪请求。不同登录周期和地图代次的响应不能互相覆盖。断线或事件缺失时重新同步。
3. [世界视图](../web/src/world/view.js) 管理地图、镜头和移动，[玩法面板](../web/src/gameplay/panel.js) 与[社区面板](../web/src/social/community.js) 显示服务器确认的状态。浏览器不决定物品归属、交易结果或移动合法性。
4. [HTTP 层](../server/internal/httpapi/api.go) 核对来源、会话、请求字段与 CSRF。[会话层](../server/internal/session/service.go) 协调租约、版本、领域规则与事件发布。[存储层](../server/internal/store/README.md) 在事务内保存资产和回执。响应丢失时先核对原请求号，避免重复提交。

[人物层](../web/src/world/npcs.js)按当前地图合并本地可见角色与服务端投影。脚点决定深度，透明像素和被前景遮住的区域不抢点击。[交谈控制器](../web/src/gameplay/npc.js)负责对话选项、定位、窗口退出和关闭迟到的异步答复。人物图号与业务键分开。导航、任务簿和库存按钮只能带路。

[会话层](../server/internal/session/npc.go)在当前登录、角色和入图代次内维护一次谈话，选择服务会更新序号。办理动作先查原号回执，再检查序号、分支、有效期、停步和距离。资产版本、价格、背包容量和归属继续交给各领域校验。详见[动作契约](../server/contract/README.md)。数据库结构仍为 015，城镇人物和野外分区更新改变了内容摘要。需要升级时只对停服副本按[内容发布说明](../server/content/PUBLISH.md)核对前后摘要。

## 对话、任务和角色存档

[原位人物](../server/internal/story/sites.go)按地图和个人进度各给出一个当前话题。同一脚点可以挂多个不同入口。角色换图、下线或离开后，客户端丢弃旧选择，重新点人取得当前回应。任务簿从 94 条定义与个人状态显示进度，当前寻路目标还会随香柚、碑文与箱子变化。展示原卡不触发接取。

[会话](../server/internal/session/story.go)核准逐页回答、近身与确认，[任务实现](../server/internal/quests/story.go)在资产副本上应用本次命令。存储层锁定现有位置和资产后[复算变化](../server/internal/store/story.go)，核对物品实例、交宠格、经验和开关，和回执一起提交。一次重连可能先收到较新的世界快照，浏览器仍以原单的资产版本核验回执。

## 浏览器目录

[入口清单检查](../server/contract/entry.py)核对脚本加载顺序和样式。页面仍使用带 `defer` 的普通脚本。添加文件时同步修改首页与检查用例。

| 目录 | 职责 |
| --- | --- |
| [core](../web/src/core/) | 连接、重连与状态同步 |
| [world](../web/src/world/) | 场景、移动、寻路、角色和物件渲染 |
| [gameplay](../web/src/gameplay/) | 战斗、探索、经济、收集与宠物 |
| [social](../web/src/social/) | 聊天、好友、队伍、交易与公会 |
| [ui](../web/src/ui/) · [styles](../web/styles/) | 登录、选角、战斗界面、小地图、音乐与样式 |

[窗口管理](../web/src/ui/windows.js) 处理独立面板、焦点和边界。[常驻区](../web/src/ui/dock.js) 连接面板与快捷入口，[快捷栏](../web/src/ui/shortcuts.js) 处理绑定和目标。[新手引导](../web/src/ui/guide.js) 从当前进度生成下一步建议。检查变更时需同时覆盖面板开关、输入法组合、窗口切换、断线重登与角色切换，核实旧面板不会发出新命令。

## 野外怪物

[分区配置](../server/internal/combat/habitats.json) 与 [地形分配](../server/internal/combat/field.go) 生成可复算的巡逻起点。素材、地图和任务共同进入发布检查，旧任务及首领保留独立来源。活动范围可伸到旧出生层之外。分区只决定怪群的活动约束，不改变通行和传送门判定。当前 81 张图有 74 张分布怪物，发布表的 8052 个位置包含 7865 个分区起点和 187 个独立保留点。巡逻、击杀和补位会改变实时可见数量。

[战斗场景](../server/internal/combat/habitat.go) 按有人地图推进，休眠地图在恢复写入前分离副本。实例号随补位更新，服务端按角色附近的公开变化推送。客户端的[场景指令](../web/src/gameplay/field.js) 绑定本次入图、角色、出战成员和实例号，收到移动确认和匹配快照后再判断射程。最终攻击、拾取和经验由服务端判定。见[战斗规则](../server/internal/combat/README.md)。

## 宠物实例与合成

[宠物窗口](../web/src/gameplay/pets.js)按实例号操作，[合成技艺与图鉴](../web/src/gameplay/collection.js)只展示本人已知方向。公开猎场可以列出物种与核心来源，不提供未解锁的双亲组合。等级、经验和个体属性由服务端持有。战斗使用受主人等级限制的有效值，合成使用实际等级。

附近玩家携带陌生物种时，头顶名称复用公开猎场的 `GET /api/pet-guide`。只在首次需要时后台读取，失败则显示编号，手动打开核心来源可以重试。切换角色会废弃未完成的读取。公开名称只用于他人宠物的标牌，不会解锁个人收录、来源奖励或配方。

[有向配方](../server/internal/pets/mix.go)为图鉴和实例预览提供相同的门槛与费用。十档基础率和出生等级由[成长包](../server/internal/growth/breeding.go)计算。服务端确认时重新核对接洽状态、资产版本、主副实例、价格与最终万分率。一次有效尝试的金币、实例变化、技艺经验、方向保护和回执同事务写入。重连后按原请求号找回结果。见[存档与对账](../server/internal/store/README.md#s5-宠物与合成对账)。

## 资源与发布

[资源工具](../scripts/assets.py) 在临时目录构建，逐项校验文件与服务端地图后，再安装到 `web/assets/`。Go [静态服务](../server/internal/httpapi/assets.go) 根据首页和已发布的资源清单限制可访问的文件。未列入清单的配置、数据库和调试文件均不对浏览器开放。

源码 URL 与磁盘路径对应，例如 `/src/main.js` 对应 `web/src/main.js`。生成文件保留清单指定的 URL，例如 `/world-data.js` 对应 `web/assets/world-data.js`。服务端先检查请求白名单，再定位磁盘文件。发布打包使用磁盘路径，详见[资源管线](../server/world/README.md)。

[地图物件动画](../tools/build_map_motion.py)和[装备动作](../tools/build_gear_motion.py)与角色素材一起生成。更换客户端素材后，重新运行 `make assets` 和 `make check-assets`。

有摘要的静态资源使用强 ETag 和 `private, no-cache`。每次复用都要重新验证。开发时文件身份、大小或修改时间变化会改用 `no-store`。换包测试须区分首次下载和条件请求，核对响应标签与当前安装文件的 SHA-256，不能只看文件名和时间。

[发布目录](../server/content/v010.json) 固化内容规则和资源指纹。地图通行数据由 Go 内嵌图集提供。更新图片、规则和数据库结构分别需要校验资源、确认内容版本和运行迁移，具体见[内容发布](../server/content/PUBLISH.md)。

## 改动边界

- UI 调整优先在相应面板和 [JS 测试](../tests/js/) 完成。需要新操作时同时更新 [API 契约](../server/contract/README.md) 和两端验证逻辑。
- 新玩法放到对应的 [Go 领域包](../server/internal/)，跨角色写入必须覆盖权限、失败回滚、重复请求与断线恢复。
- 一次性实验与个人运行记录保存在本机 `var/`。长期保留可重复测试、稳定数据和维护说明。
