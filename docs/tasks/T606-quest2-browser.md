# T606：任务2有限离线Chrome工具

2026-12-08，隔离基线732e685，`codex/t606-quest2-browser`。仅新增浏览器脚本、专属纯单测和本文档；无生产/public/UI/既有测试修改。子agent未运行Chrome、HTTP服务器、实服API、SQL、网关、登录或缓存构建；实际浏览器验收留root。root报告732e685全默认4908Python/全部Node/图标与旧五图轨迹已过；直接复用，不重复执行。

## 正常入口与边界

`tests/browser/test_quest2_ui.py`直接复用T568 `test_quest_action_browser.py`的随机127.0.0.1静态服务器、原生LiveConnection fetch、严格按序API路由拦截、完整正常index、资源响应SHA核对与清理。每个API仅内存返回，静态服务器拒绝API；无真实游戏连接。页面明确红色`OFFLINE / SYNTHETIC 任务2`标志。事件沿生产`LiveConnection.event → GameplayUI/QuestActionUI/NpcUI`；EventSource生命周期合成，不宣称真实SSE或原包传输。

源于T592形状的完整合成背包17槽、task1=2、六口袋宠，017/NPC251位置；故意将槽14的354改为count2、option7/option_level2/synergy4/synergy_level1，并添槽16第二堆354×3。因此这不是T592真实快照或当前资产实测。42/A7/三条85仅离线字节；生产ConsumptionQuestIntent及现有decoder生成逐步收据，使用T600已固定原文合成A7，不重做协议调查，也不把复用生产模型称为独立模型验证。

五个有限场景、七张截图：

- 正常NPC open→原choice2→101领取预览；354计入装饰首堆，总数5，说明按首个槽消耗；取消零新增POST。
- 一次专用领取API；42、A7、两条85仍pending/共锁；第三85后确认，完整库存逐字段/金币/宠物比较，第二354堆不动。
- 进行中普通open→32；恢复之叶0仍可明确提交，原文拒绝，资产不变。
- 一次领取中断，缺最后85；生产refresh只有一次GET，新epoch完整快照恢复全部库存和任务日志；旧操作仅unconfirmed历史，迟到HTTP/旧epoch/旧stream不补ACK、不重发。
- 完成快照仅显示已完成，普通NPC251 open禁用，保护隐藏switch10。

精确请求预算9 API（3 open、2 select2、3 quests/action、1 state GET），全请求上限1024、总时限180秒。报告含实际源/响应SHA、合成原包hex和收据序列、所有请求、资源列表、每场景截图及截图SHA、禁止请求、异常及清理状态。必须实际加载017资源及NPC251图集。不会固定六/八地图或资源总数，允许主缓存新增地图。

## root调用

需要Python3、现有Playwright Python包、Google Chrome、完整正常web缓存。子树未生成缓存不是回归；可只读使用主库缓存。示例从此子树运行（baseline须取当前已审查且与asset-root全部tracked web逐字节一致的提交）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_quest2_ui.py \
  --baseline cb06e9e \
  --asset-root /Users/jun/Repos/lrmm-web/web \
  --output var/t606-quest2-browser-01
```

`--asset-root`指完整web目录，等价于既有`LRMM_WEB_ROOT`，只读；默认Chrome路径沿T568，可用`LRMM_CHROME`覆盖。输出必须是执行脚本所在checkout的新`var/t606-quest2-browser-*`，不能覆盖既有证据。若root集成后执行，输出位于主树var。正常source mismatch先失败，不放松指纹。

## 本次已执行与待验

- `PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_quest2_ui.py --help`通过，未导入Playwright或启动进程/服务器。
- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_quest2_browser_driver.py -v`：5项，0.050s，零skip。核import/help无socket/process/assets、输出隔离、逐包pending→confirmed、首堆字段/非目标资产、原拒绝、复用API禁止generic写choice。
- SETUP的`node --check`与`git diff --check`通过。
- 尚未Chrome执行，尚无截图/var产物；不宣称DOM或布局通过。059/023移动、怪197自然掉落、实际任务2领取/提交、真实恢复、SQL保存及隐藏阶段皆不是此工具的完成证据。

停工交付。按里程碑规则保留此树至root实际Chrome验收及补丁等价集成完成；归档root运行产生的必要报告/截图后再清理，本文不执行删除或变更main/推送。
