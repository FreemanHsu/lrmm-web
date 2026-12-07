# T246 — 首次奖励正常入口有限离线 Chrome 验收

2026-12-07；分派共同冻结 a2f5466。只新增 `tests/browser/test_starter_reward_offline.py`、`tests/unit/test_starter_reward_browser_harness.py` 和本文；生产修改由 root 负责。没有执行 Git 命令，实际运行字节由每轮 SHA256 清单标识。已读 README、CURRENT、CONTRACTS、T242/T243/T232 及生产组件；未发现适用 AGENTS。

## 范围与隔离

实际 Chrome 加载正常 `web/index.html` 和全部生产脚本，核实既有 StarterRewardUI/NpcUI/LiveConnection 实例；实际 DOM choice2、取消、确认、选择器和共享按钮均运行生产事件处理。只有 live.post/get 和 EventSource 网络运输使用纯内存替身；仍走生产 LiveConnection.refresh/openEvents/sync/event、页面 hydration 和各 UI 状态机。NPC 菜单、可用候选、journal 收据、角色/物品/宠物均合成，不代表任何实际领取、原 NPC 部署位置、随机产物或服务端后态。

只允许新输出 `var/t246-starter-reward-browser-*`，拒覆盖、越界、符号链接逃逸。import/--help 不启动进程、socket、server 或读取资源。静态服务只绑定自有随机 `127.0.0.1:0`，硬拒18800，白名单仅规范 GET 静态资源；API、其他 origin、方法、编码/穿越路径均拒。fetch/XHR/WebSocket/原 EventSource/sendBeacon 在页面 init script 中拒绝，Playwright context 路由另拒非白名单并禁止 WebSocket/service worker。内存 POST 仅允许严格六候选字段加 UUID 的 `/api/npc/starter-reward`，GET 仅 `/api/state`；不提供 live URL 或联网放宽开关。结束只关闭自有 browser/server/driver。

截图将正常 NPC 与奖励面板置于红框 OFFLINE / SYNTHETIC — NO ACTUAL GAME 容器；不是整页布局、地图世界或 Windows 原版视觉验收。不能把页面路由拦截宣称为操作系统全部后台网络审计。没有读取本地配置、秘密、真实 journal、SSH、SQL 或访问实际 gateway。

## Guard

10 项纯 guard 通过：惰性 import/--help、随机 loopback 静态白名单、拒18800/外部 origin、输出保留/逃逸、无 live override、源码与缓存哈希覆盖、生产组件和运输边界、Node 实际执行五种 transport 拒绝、mock Chrome 启动失败仍清理 server/driver并保留报告。guard 不启动真实浏览器、socket 或 HTTP 服务；mock failure 打印 `failed/launch_chrome` 是预期断言。

## 首轮证据与生产发现

- 01：沙箱随机 loopback bind PermissionError，未启动 Chrome；源指纹稳定、失败报告保留。依已授权离线 Chrome 范围请求窄升级后运行后续轮次。
- 02：真实 Chrome 前两组通过后，合成新快照 journal revision 错从1降0，生产保守保留旧收据导致后续 preview 禁用。修正合成revision不回退，不修改生产/断言。源稳定、零页面/console/网络错误，自有清理完成。
- 03：真实 Chrome 前五组通过；transitioning 正常清空 liveWorld 后，下一 offline 测试夹具仍读取已空world，发生 evaluate TypeError。删除该无用夹具读取，不改变业务断言。源稳定，自有清理完成。
- 04：真实 Chrome 前7组通过，在共享锁严格断言失败：13项具有有效选择的正常控件中，NPC、商店、复活查询、攻击/停止、拾取、药水使用/移动、拆分、召唤、施法11项 disabled=true；`live-talk`、`live-travel` 为false。保留 `shared_button_states_during_preview` 与9截图。root 已收到生产缺口；未放宽断言，待修后新目录重验。后续 live-coast 单独严格断言在04尚未执行。

04在失败前只有4个合成专属POST、3个合成GET，没有实际 API/WS 请求，page/console/response error为0；源稳定且browser/server已关闭。04报告保留于 `var/t246-starter-reward-browser-04/report.json`。已本人查看04预览截图，合成标记与原正常组件可见。

## 复现

```sh
python3 -B -m unittest discover -s tests/unit -p test_starter_reward_browser_harness.py -v
.venv/bin/python -B tests/browser/test_starter_reward_offline.py --output var/t246-starter-reward-browser-NEW
```

每轮必须新目录。实际浏览器只在明确离线授权下运行。不得把有限合成验收作为真实奖励、随机六宠、时效、复活点、耐久存档、恢复/重登实际结果或全默认回归的替代。

## 后续修复验证过程

root修复 `world-player.js`：三传送按钮disabled包含奖励busy；实际handler入口及自动步行await后/发送前重查奖励锁。05原13控件断言全部通过，另通过有效商店购买确认锁与三handler直接调用的零POST/精确提示；9组后因测试错误标签包含未转义引号触发evaluate SyntaxError。该测试拼接用JSON字符串编码修复，未修改业务预期；05源稳定，自有清理完整，失败保留。

06同样通过前9组及前16种外部锁，最后 `npcUI.flow.uncertain=true` 加既有dialog的防御性合成状态未禁choice2。读生产 `DialogSession.request/expire` 确认都清dialog，合法后端单快照不会产生该组合；因此这是不一致合成flow，不能报告成已证实可达的生产缺陷。root决定加入保守UI防御（只检查npc flow pending/uncertain，不检查npcUI.busy以免正常run预览自锁）；06完整保留，源稳定/实际API与页面错误0/自有清理完成。

## 07 完整有限通过（待 root 独立验收）

`var/t246-starter-reward-browser-07/report.json` 为 **passed**：Chrome159.0.8154.58 / macOS27.0.1 arm64 / Python3.14.4。11组、11截图；54静态请求、53个实际加载缓存、196个源码/静态文件前后SHA一致；4个内存专属POST、3个内存GET，全部mock POST已结清。actual API尝试/WS/page error/console error/HTTP error均0，browser/server清理完成。

11组覆盖：

1. 正常index/实际生产实例，原NPC菜单choice2本地预览/取消零POST。
2. 确认双击只发唯一严格候选字段+UUID专属POST；当前SSE优先迟到HTTP错误，角色/宠物/背包不变。
3. 未知HTTP走生产refresh/openEvents/GET state，不重发。
4. same-epoch refresh保持在途锁，completion只追加GET。
5. 新epoch历史保留；旧HTTP、旧epoch与旧stream事件不覆盖、不触发GET。
6. transitioning/offline完整snapshot保留历史收据，差异路径作为纯文本，不插入HTML。
7. match/mismatch/incomplete均维持存档未核/复活点未知，收据不生成任何物品或宠物。
8. 13个具有有效前置选择的共享控件在奖励预览下全部禁用：NPC open、shop open、revive open、attack/stop、pickup、HP use、inventory move、transfer confirm、summon confirm、skill cast、teleporter talk/travel；移动command返回pending，资产与POST计数不变。talk/travel即使直接调用onclick也精确提示奖励锁且无尝试POST。
9. 地图111有效商店购买confirm和coast入口也被锁；coast直接onclick同样精确提示且零尝试POST。
10. 17种共享flag禁止正常菜单预览；NPC pending/uncertain仍附dialog属于明确的不一致防御性合成覆盖，并非后端合法状态可达证明。
11. 同revision候选改变取消草稿；畸形summary/storage_fault保守锁定。

报告 SHA256：`e6964ffea9ee69ba88b15970dd87bcd5d9ed1f3682b2a7d86aac6a6915f8c86b`。复算196源、53缓存及11截图与报告全部一致。04失败报告SHA仍为 `1ea61f51ae170ce24305ca01e907e71c2ae7318f03650933e5560721b66ea429`，未覆盖。

当前实际关键生产SHA：world-player.js `9d297d196e117c43c2ffca8585b12157fa1e7e368042a5618b43457b500da19d`；starter-reward-ui.js `98d11d7ec7afb83c51b68cdca690b4d76dd33be8e838dce54f58fc9dd994e47e`。a2f5466只是最初分派基线，07已包括root两处修复，以完整报告指纹为准。

本人查看02预览、05同epoch flight、07offline历史、08共享锁截图：合成标记清晰，历史差异的`<img...>`为字面文本，08底部数据直接读取当时实际DOM disabled，不是替代控件。05中锁正确但status是“可从新手 NPC 菜单预览首次奖励。”，属于available快照覆盖等待提示的文案边界；本测试没有验证该句适当性，已通知root独立审图决定修订，不隐藏该现象。

未验证：真实奖励API/包/随机产物/时效/部分失败、存档和复活点、正常重新登录的真实归属、真实server共享门禁、原NPC菜单内容与位置、自动步行已开始后切入奖励锁的定时竞态、其它浏览器与移动布局。三handler直接调用仅证明入口门禁，不等同在途自动步行所有切点。未替代全仓默认回归，未访问18800，未改变实际账号资产。

## 08 文案修复后最终补验

root已独立复算07全部196源/53缓存/11图与report SHA，并查看05/07offline截图，确认05在途提示需要修复。root在生产paint中优先显示flight等待（不盖过invalid/storage_fault），原07功能通过记录及截图未覆盖。子任务只新增该场景完整文本严格断言：**“首次奖励请求仍在处理中；等待状态核对，不会重复提交。”**，原菜单禁用/flight/零追加POST断言全部保留。

10 guard再次全部通过。新输出 `var/t246-starter-reward-browser-08/report.json` **passed**：11组/11图，54静态请求/53加载缓存/196源码及静态文件前后稳定，4合成专属POST+3合成GET；全部mock POST结清，实际API/WS/页面/console/HTTP错误均0，自有browser/server已关闭。Chrome/OS/Python同07。

08报告SHA256：`b4bc125bb66dbd65e31bc1b74c50575551fcf86208bad34a4e9380a8ba5f6af3`；生产starter-reward-ui.js SHA为 `53c73d3e0826b037b83ece97278cda625eca2cb6ea443b10833e1d06070143f4`。本人复算08全部源/缓存/截图摘要均一致，并确认07原报告SHA未变。已查看08的05截图：红色合成标记清晰、原choice2禁用、飞行等待提示与精确断言完全一致。

08为最终交付轮，仍仅是上述有限离线合成UI证据，root需独立复核08截图与哈希后验收。01–07全部保留，不覆盖错误夹具或修复前行为。三个独占文件交root顺序集成；没有Git操作、生产修改、真实API/18800访问、登录/领取/SQL/配置或实际资产变更；全部自有资源清理完成。

## Root独立验收

root复算07与最终08报告/196源/53缓存/11图全部一致，08报告SHA b4bc125bb66dbd65e31bc1b74c50575551fcf86208bad34a4e9380a8ba5f6af3；查看07飞行锁及离线历史、08飞行提示及原菜单预览截图。07文案边界由root修正，08显示明确处理中/不会重复提交。root将01–08共69文件5,784,924字节逐字节复制至docs/evidence/t246-starter-reward-browser-01..08并复验全部一致，原报告中的历史var路径/哈希保持不变。此验收仅实际离线Chrome，不是实服奖励。
