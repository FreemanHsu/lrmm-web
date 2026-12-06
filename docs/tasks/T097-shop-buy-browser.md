# T097 · 购买UI离线Chrome整合
基线dc79bc5+当前T093/T094/T095工作树。只写tests/browser/test_shop_purchase_browser.py、本任务单；可运行自己临时loopback静态HTTP+实际Chrome离线验证，绝不访问18800/游戏/SQL/任何账号或真实API，不改app源码/缓存/提交。参考test_shop_browser.py与test_selfheal_presentation_browser.py，将所有API请求拦截，替换live.post为明确synthetic recorder。root公共实现暂稳定；source SHA开始/结束必须一致，若变化报告重跑不要吞错。
测试通过实际LiveConnection同步/事件→world-player→ShopUI链。seed历史非认证snapshot map111/NPC66/完整pocket/gold，state.shop_capabilities[66].buy_one准确字段。当前目录21行可从T090报告选择但标记历史+synthetic，不网络真实。验证两个重复806槽只按点击slot，选择/cancel0POST、确认一次精确expected，明确拒绝反馈、SSE pending→partial→confirmed不本地改inventory/gold（只有真实合成的85投影事件/gold增量才改world）、终态先于HTTPerror、old epoch/future epoch丢弃、目录close pending不撤销、disconnect/snapshot prior_sessionunconfirmed不补买，不自动点击第二次购买。仅offline fake事件不称真实成交。
真正浏览器DOM literal文本安全、按钮禁用和确认/状态截图需标OFFLINE/SYNTHETIC；API网络0/pageerror0，输出var/t097-shop-purchase-browser（若已存在可覆盖自己的静态测试输出），报告source指纹/steps/边界。购买DOM IDs见T094。交付脚本+pycompile+实际离线Chrome结果，主复查；不改已有tests避免隐式独占冲突。

## 离线实现交付 · 2026-12-07 · 待主验

仅新增 `tests/browser/test_shop_purchase_browser.py` 并更新本任务单；未改已有测试、app源码、缓存或提交。输出写入 `var/t097-shop-purchase-browser/`。基线 HEAD 起止均 `dc79bc597e51bf91dce0e07a966bac900b4b9d91`，19个源码/种子/历史目录输入的 SHA256 起止一致，完整清单见 `report.json`。

执行 `.venv/bin/python -m py_compile tests/browser/test_shop_purchase_browser.py` 通过。实际 Chrome `159.0.8154.58` headless 通过9组步骤；API网络请求0、浏览器pageerror0、被阻断请求尝试0、WebSocket尝试0。首次普通沙箱运行因随机loopback端口bind被拒绝，未启动浏览器；随后按已授权的离线范围申请执行权限，运行通过。服务仅为本脚本创建的随机端口静态HTTP，未访问18800/真实API/账号/游戏/SQL。

- 历史无认证66/68/4A/46 fixture提供完整稀疏背包种子；地图111、NPC5:2/resource66、1000金币为明确synthetic。T090落盘报告只取21条历史目录行，保留806的slot0/13；没有重读网关或实时目录。
- 实际 `LiveConnection.sync/event → world-player → ShopUI/gameplay` 链路；`live.post` 是明确synthetic recorder，`live.refresh` 是计数器。真实页面route拦截所有API、非本源和非GET请求；service worker禁用，WebSocket阻断。
- 选slot0/13与确认前取消均零请求。slot13显式确认只录一次精确expected/slot/revision/epoch/UUID body；明确拒绝保留有效选择并显示原文，恶意样式HTML物品名/拒绝消息均只为literal文本，未生成img。
- pending/partial购买事件禁用新购买/open/cancel，不改背包与金币；old/future epoch的购买、目录及金币事件丢弃。pending关闭只录目录close，购买状态仍显示；confirmed SSE先于HTTP异常仍保持终态，零refresh/补买，且终态本身也不改资产。
- 只有显式合成的parsed-85 `inventory_delta` 和绝对金币事件更新对应投影。随后断线/新snapshot将旧pending展示为prior_session unconfirmed，不重开确认也不补买；能力缺失只读、金币99时两个按钮禁用。独立未知HTTP用例仅mock refresh一次，保持资产并禁自动重买。
- 4条synthetic命令为三个独立测试意图的buy（明确拒绝slot0、终态竞态slot13、未知结果slot0）与一次目录close；它们不是自动补买，也没有任何网络POST或实际购买。

7张截图均内嵌 `T097 OFFLINE / SYNTHETIC` 横幅，包含确认、明确拒绝、partial待确认、关闭目录待确认、合成终态、prior_session与未知结果；已目视确认确认页和关闭待确认页清晰。`report.json` 保存步骤、结构化synthetic请求、指纹与边界。输出为离线合成整合证据，不称真实成交，不证明真实9D/服务端ACK/SQL serial、原Windows表现或SSE网络传输；主需复查源码与报告后验收，公共源码再变化必须重跑。
