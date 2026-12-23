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

1. [首页](../web/index.html) 声明样式和脚本顺序。[启动脚本](../web/world-player.js) 检查主机和端口，[页面控制器](../web/remake.js) 负责登录、选角和建角。
2. [连接层](../web/remake-connection.js) 获取配置、维护 SSE、同步快照并跟踪请求。不同登录周期和地图代次的响应不能互相覆盖。断线或事件缺失时重新同步。
3. [世界视图](../web/remake-world.js) 管理地图、镜头和移动，[玩法面板](../web/remake-game.js) 与[社区面板](../web/remake-community.js) 显示服务器确认的状态。浏览器不决定物品归属、交易结果或移动合法性。
4. [HTTP 层](../server/internal/httpapi/api.go) 核对来源、会话、请求字段与 CSRF。[会话层](../server/internal/session/service.go) 协调租约、版本、领域规则与事件发布。[存储层](../server/internal/store/README.md) 在事务内保存资产和回执。响应丢失时先核对原请求号，避免重复提交。

## 资源与发布

[资源工具](../scripts/assets.py) 在临时目录构建，逐项校验文件与服务端地图后，再安装到 `web/`。Go [静态服务](../server/internal/httpapi/assets.go) 根据首页和已发布的资源清单限制可访问的文件。未列入清单的配置、数据库和调试文件均不对浏览器开放。

[发布目录](../server/content/v010.json) 固化内容规则和资源指纹。地图通行数据由 Go 内嵌图集提供。更新图片、规则和数据库结构分别需要校验资源、确认内容版本和运行迁移，具体见[内容发布](../server/content/PUBLISH.md)。

## 改动边界

- UI 调整优先在相应面板和 [JS 测试](../tests/js/) 完成。需要新操作时同时更新 [API 契约](../server/contract/README.md) 和两端验证逻辑。
- 新玩法放到对应的 [Go 领域包](../server/internal/)，跨角色写入必须覆盖权限、失败回滚、重复请求与断线恢复。
- 一次性实验与个人运行记录保存在本机 `var/`。长期保留可重复测试、稳定数据和维护说明。
