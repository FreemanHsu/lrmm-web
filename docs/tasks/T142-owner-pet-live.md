# T142 被动宠物真实 Chrome 回归（root实服通过，T144复核通过）

2026-12-07。准备起点为 `54ca64e` 加冻结 T135–141 接线；root 随后已归档提交 `551e7eedddffac9046d3830d147de58ffe7e4b1a`。本任务只新增 `tests/browser/test_owner_pet_live.py`、`tests/unit/test_owner_pet_live_harness.py` 与本任务单。未修改生产代码、总文档或旧测试，未 commit。已读 CURRENT、CONTRACTS、T135、T141、transfer merge live 工具、standalone browser 示例和真实 LiveConnection/owner UI/entry 模型。

## 执行边界

本次只准备和离线验证，**没有访问 18800、登录、启动浏览器、读取配置/凭据、执行 SQL 或操作游戏资产**。root 后续持单一游戏租约审阅后运行。脚本不启动/重启/停止网关、不接管现有角色、不操作未知进程。导入无 I/O 执行副作用；Playwright 延迟到 main 内导入。

真实执行必须同时提供 `--exclusive-root-lease`、`--allow-login-readonly`、`--output` 新的仓库 `var/` 子目录、`--loaded-source-digest` 精确当前源码摘要。输出路径解析后拒绝 var 本身、越界和已有目录。`--print-source-digest` 是独立纯离线模式，不能和执行参数混用。磁盘摘要不能证明运行中网关加载版本，因此 loaded-source 是 root 的外部核实声明。

root 审阅并核实实际加载源码后可用以下命令模板；此处仅为说明，准备阶段没有执行：

```sh
python3 tests/browser/test_owner_pet_live.py --print-source-digest
python3 tests/browser/test_owner_pet_live.py \
  --exclusive-root-lease --allow-login-readonly \
  --loaded-source-digest <上一步摘要且root确认已加载> \
  --output var/t142-owner-pet-live-01
```

默认实际 Chrome 可执行文件为 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`，允许 root 用 `LRMM_CHROME` 指定已确认的 Chrome。headless、新 context、禁 service worker。不会录 HAR、trace、视频、console 内容或完整页面截图。

## 计划步骤与断言

1. 第一项网络操作严格为固定 `http://127.0.0.1:18800/api/state` GET；要求 standalone、offline、connected false、ready false。禁代理和重定向。每次页面 login POST 转发前再次检查 offline/epoch/源摘要，拒绝借用现有连接。
2. 点击真实 `#live-connect` 正常登录。要求相对离线 epoch 恰加一、无 retry 增长、完整 pets/skills 屏障、八宠、容器 revision 至少 8；逐宠检地址、正且唯一 generation、projection revision/provenance/stats_current。校验 origin 120B/hash/地址/resource，在输出中只保存 origin 地址和 SHA，不保存原始 record_hex。
3. `latest` 必须恰为主人 slot0/generation0 与所有 active slot+1/generation；真实 LiveConnection.motion 与 sim 的 serverSlot/generation 必须同集合。通过真实口袋 DOM 按钮逐个选择现有 pocket 宠物，读取并核 `#pet-detail` HP/资源/选择槽，截图只裁剪宠物面板。不会点击地面、攻击、背包或管理按钮。
4. 页面真实 reload 后读取 `/api/config`，只在页面内存赋给新 LiveConnection 的 token/mode，再调用真实 `live.refresh()`。这是新页面正常 logout 需要的内存 token，不保存 config、不打印 token、不调用 connect/login。要求同 epoch、宠物 generation 不变、公共资产一致及真实 SSE GET/200、页面槽位与详情仍吻合。
5. 调用正常退出按钮 handler，核状态 offline/connected false/ready false；保存第一轮完整 zone packet_counts。再次正常页面 login，要求新 epoch，八宠占位/resource 和其他选定稳定字段、所有 inventory 记录数量/槽位/其他稳定字段、金币与首次实际快照一致；再核 sim 和 DOM。再次正常 logout，保存第二轮包审计。
6. 成功仅允许 POST 序列 login/logout/login/logout。每轮仅允许 zone send 100 (64 入图)、105 (69 ready)、None (空 heartbeat)，64/69各恰一次；任何其它非零 zone send 均拒绝，包括移动72、攻击、8C/8D、拾取、物品、NPC、经济指令。此允许集已只读核 client.py/standalone.py。

浏览器 route 仅允许同一精确 loopback origin 的现有 web 静态 GET（含常规 favicon GET）、`/api/config`、`/api/state`、`/api/events` GET，以及当前精确阶段空对象的 login/logout POST。拒绝其它 API、外部 origin、不同端口、query、fragment、其它 method、WebSocket。POST 只记录路径/method/阶段，不记录 body、headers 或认证资料。SSE 证据来自实际浏览器请求/200响应，未模拟 SSE 或注入游戏状态；不宣称本轮诱发并验证了动态 53/8E/8F/BC/BD。

## 清理与证据

只有本脚本真正准备转发自己的 login POST 后才标记拥有清理责任，即使响应或 ready 失败也负责 finally 正常 logout；初始状态已有连接或登录前失败不会 logout 他人。finally 不依赖 Chrome 存活，使用禁止代理/重定向的固定 loopback config GET（token 仅内存）及 logout POST，等待实际离线并保存前后公开状态。清理失败保留错误，报告不得 pass；不自动重登、不补偿、不重发游戏操作。

输出 `report.json` 保存 commit 与生产源码/脚本 SHA 前后、实际 Chrome version、各阶段 epoch/retry、公开宠物/物品/金币摘要及稳定资产 SHA、真实页面 motion/sim 对应关系、DOM 详情、实际 API GET/POST 路径与响应 status、每轮 zone 包计数、局部截图名。不持久化完整 `/api/state`、`/api/config`、账户列表、认证票据、serial 或 SQL。固定自有错误保留说明；外部异常只记类型，避免异常内容泄露认证数据。任何源码或 commit 变化、浏览器错误、被拦截请求、缺少离线证明均不得 pass；失败证据不删除。

首次登录的公开资产是本次比较基线，不硬编码旧地图、坐标、槽值、金币或工具会话号。每个在线检查点比较稳定字段；HP/MP、status、物品/宠物装备 duration、origin hash 等单独原样记录，允许自然变化，不把这些变化解释为本工具执行管理操作。generation 仅同 epoch reload 要求不变，新登录可重新分配。重新登录一致性是公开快照观察，**不是 serial、数据库保存或完整原始120B不变的声明**。

## 离线验证

```sh
PYTHONPATH=tests/unit python3 -m unittest test_owner_pet_live_harness -v
```

13 项纯 helper 测试通过，覆盖导入时禁止 socket/HTTP/process/source read、缺参数拒绝且无网络、摘要模式纯离线、输出越界/已有目录拒绝、origin/method/阶段/空 POST 请求边界、已有会话拒绝、全部非64/69 zone发送 opcode、origin bytes/hash检查及证据白名单、八宠/严格代际/稀疏slot/latest、真实 BD `stat_delta` provenance、自然时效允许但资产数量/位置/resource/gold保护、sim实际slot对应和异常/重定向脱敏。所有 fixture 均合成，未运行 main 的真实执行路径。

root 仍需审阅、冻结提交脚本后按单一租约执行真实 Chrome。此交付只满足工具准备与离线 helper 验证，不宣称浏览器/实服验收成功。


## root实际执行（ade9a2c，等待T144独立证据复核）
root在核旧网关offline后停止自有8446并加载生产551e7ee，新13557/parent13550/cwd本仓库/loopback18800，离线epoch0。冻结工具ade9a2c、loaded-source digest46e8e24a9d151608dcad80d2b0ac71991ed4641a2bf236243c96a1f8bbb344aa，经13helper主复验后实际执行，var/t142-owner-pet-live-01 PASS。
Chrome159，真实GET/SSE200、两次登录/正常退出及reload复用：0→1→reload1→logout2→3→logout4；retry不增。8pet/31item/gold4172224835、111/(176,116)及所比公共稳定字段一致，资产摘要58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4；每会话zone TX仅64/69各1，未发任何管理/移动/经济。完整报告和3宠物面板裁剪截图字节归档docs/evidence/t142-owner-pet-live，root审报告/全部源hash与最后截图。最后正常offline4，操作权释放。source/commit前后一致，无浏览器或请求错误。
这是新代码实际被动快照/页面/SSE连接与正常重登证据；没有诱发动态生命周期、53/8E/8F/6E、稀疏移动、serial/SQL、管理保存或原Windows对照。历史T128 SQL仍是旧独立证据，不充作本轮SQL实测。

T144独立复核限定PASS，见T144任务单：57源码hash（50Git/7生成缓存）、两会话、三个实际SSE GET/200、5在线稳定资产、3阶段动作/15详情与公开快照、3截图和最后offline4均交叉核验；13helper复验。实际后台自然BD被观察，但不扩称动态管理或SSE事件到DOM完整因果验证。
