# T568 — 任务正常页面离线交互驱动

基线 `1fcdfa0`；隔离树 `/Users/jun/.codex/worktrees/t568/lrmm-web`，分支 `codex/t568-quest-browser`。只新增 `tests/browser/test_quest_action_browser.py`、`tests/unit/test_quest_action_browser_driver.py` 和本文。复用 T567 接线、T565 UI 契约和 T435 正常页 fixture 形状；没有导入历史实服 driver，没有修改生产或公共文件。

## 验收范围

驱动加载未改写的正常全页面 `web/index.html`，保留 `LiveConnection.get/post` 原实现与浏览器原生 fetch。随机 loopback static server 只读服务 web；Playwright route 只兑现当前显式排定的合成 `/api/npc/open`、`/api/npc/select`、`/api/quests/action` 或一次 `/api/state`，不转发 API。额外路径、字段、请求、重发 UUID、查询参数、外部 host、WebSocket、XHR、beacon 均阻断并使验收失败。普通 NPC selector1 使用原 open 入口，select 仅2..5；6/12必须进入任务 preview。

七项有限页面检查：

1. 正常任务工具栏打开；NPC210 的原编号6按钮进入可确认预览，取消零POST。
2. 原 NPC 对话按钮与2..5选项的精确普通请求通道。
3. 一次精确领取POST；重复激活禁用按钮不再发送；pending阻止属性/背包/装备/仓库与真实画布点击移动；合成42衍生日志先经生产 `LiveConnection.event → world-player → GameplayUI` 投影，pending收据保持独立；再提供合成A7合格完整收据，锁释放，金币/物品不预测变化。
4. 原编号12按钮进入提交预览，取消零新POST；缺珠也可确认一次；rejected与德比回复、进行中日志分开显示并释放锁。
5. 未确认HTTP结果触发生产refresh、一个合成EventSource生命周期和恰好一次原生GET state；任务仍锁定且零重发。
6. 实际document reload创建全新UI，再用合成完整43状态同步；没有任何收据仍显示日志已完成，不能显示本次已确认。
7. 390px正常任务面板无横向溢出，确认/取消可见可用。

每条事件明确记为 synthetic，并由生产 `LiveConnection.event` 分发。EventSource仅合成生命周期，**不是实际SSE线包**。全部任务、NPC、位置、资产和收据均合成；页面截图额外加入 `OFFLINE / SYNTHETIC / NO ACTUAL GAME` 标识。驱动不验证实际网关归因、42/A7包解析、隐藏switch、随机三珠掉落、实服领取/完成或持久化保存。

## root 运行

先将提交集成到主库，再由唯一root运行；主库现成web缓存只读，无需构建或复制配置。`--baseline`必须选包含已审查生产web的提交；若生产后续变化，先审查并传新基线，不能绕过指纹校验。

```sh
cd /Users/jun/Repos/lrmm-web
python3 -m unittest tests.unit.test_quest_action_browser_driver -v
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web python3 tests/browser/test_quest_action_browser.py --baseline 1fcdfa0 --output var/t568-quest-browser-01
```

运行前要求实际可用的 Playwright 与 Chrome（沿既有 `LRMM_CHROME` 或标准 macOS Chrome 路径）。输出必须是不存在的直属 `var/t568-quest-browser-*` 目录。无实际18800、账户、登录、移动API、SQL、配置或共享缓存写入。180秒/1024请求上限；异常进入报告并关闭自有browser/staticserver，不接管或终止其它进程。浏览器路由与禁用背景联网参数不声称OS级网络审计。

输出含driver源码副本、完整生产tracked web指纹、实际服务响应指纹、稳定性复核、合成API/事件/检查记录、7张任务面板截图与1张全页面截图，失败时另存failure.png；报告记录基线、随机origin、浏览器版本、开始结束时间及清理结果。root仍须目视截图，不能仅凭exit0宣称视觉验收。截图/报告仅本轮新目录；不覆盖旧失败证据。

## 本次验证与收束

子agent仅完成编写及纯测试：6项 `unittest` 通过（0.007s），内嵌GUARD/SETUP经Node语法检查通过。首次纯测试暴露macOS临时目录 `/var → /private/var` 的fixture路径比较问题，已将测试临时根resolve后重跑通过；未据此修改生产。没有运行Chrome、staticserver、API、实服、SQL或配置操作；无可证实生产缺陷结论。正常浏览器运行结果待root，不能将本提交当作浏览器通过记录。

必要源码/复现材料全部版本化，无独有必要var产物。交付提交后停工；每里程碑由root核集成/补丁等价、验收、无活跃使用和未保存成果后，先归档其实际浏览器报告/截图再清理本任务树和临时分支。保留main/主集成分支/用户分支，不改历史、不推送。

## root实际离线Chrome验收
原c9b1aae→ec72001，root6单元0.006s通过。使用生产web1fcdfa0与当前driver实际Chrome01：7组正常页面接线、9次严格合成API、8图通过，5.897s；88源/36Git网页/84实际响应指纹稳定，390px无横向溢出。root目视领取预览/单日志未确认/无收据已完成/窄屏提交四图，全部显著合成标识。Chrome和随机static server均关闭，未访问真实18800/游戏/SQL。evidence/t568-root-verification.json和t568-quest-browser-01。可验收此离线交互子范围，实服任务仍待T569。
