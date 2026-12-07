# T435 · 正常技能学习离线 Chrome 验收

基线 `3c88ca046938494e1c9d078291ad8d153d0e220a`，隔离分支 `codex/t435-skill-learning-browser`。仅新增本任务单和 `tests/browser/test_skill_learning_offline.py`；未改公共前端。复用 T417 的独立静态服务器和浏览器 transport guard，不重新研究原规则或资源。

## 可复现运行

```sh
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web \
/Users/jun/Repos/lrmm-web/.venv/bin/python tests/browser/test_skill_learning_offline.py \
  --output var/t435-skill-learning-browser-rerun
node tests/js/test_skill_learning_ui.js
```

输出目录必须全新且是当前仓库 `var/t435-skill-learning-browser-*` 的直接子目录；默认完整基线已固定，可用 `--baseline` 显式指定后来审核过的前端提交。运行前逐项比较 git 跟踪的完整 web 源码与该提交，拒绝混用前端版本。`LRMM_WEB_ROOT` 只读共享已填充静态缓存；无缓存生成、下载或写入。真实 Chrome 默认 `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`，可用 `LRMM_CHROME` 指定已有安装。

随机 `127.0.0.1` 静态端口显式禁止18800，只允许无 query 的本地现存 GET 文件，拒绝 `/api` 与越界路径。浏览器路由双重限制；fetch、XHR、WebSocket、sendBeacon 默认抛错，EventSource 仅替换为无网络内存恢复替身。`live.post/get` 仅允许列明合成端点且记录 `synthetic:true,actual_network:false`。正常 index、生产 UI、LiveConnection、世界状态投递、共享门禁和渲染循环均保持生产实现。界面注入醒目合成横幅；地图另有合成实体标记。

## 结果

第03轮 `var/t435-skill-learning-browser-03/report.json`：PASS，Chrome `159.0.8154.58`，4.486秒。32项跟踪前端源码与冻结基线一致；72次静态请求和72项响应体SHA核对通过。零 console error/pageerror、零被拦网络尝试、零 forbidden transport；4个内存POST（202一次、学习三次）全部settled，一次只读恢复。源文件hash稳定，浏览器与静态服务器均关闭。未访问实服、凭据、SQL、真实 journal 或控制已有进程。

9组机制通过：

1. 正常 NPC267 唯一201按钮打开root学习面板、实际费用3000GP/0SP和学习后0级说明；没有自锁。显式取消零POST；收起仅隐藏且保留草稿，重新打开取消解锁。202仍走原普通NPC选择。
2. 学习预览锁住商店、物品、装备、成长、SP分配及真实canvas点击移动；成长/SP真实草稿、合成商店/物品busy反向禁止学习，无递归。
3. 同epoch权威金币变化、菜单revision变化、费用候选变化使草稿失效，不发送。
4. 真实确认按钮双击仅发送一个精确请求，candidate去cost再加request_id，expected完整精确；收起不撤销flight。不匹配收据不确认；匹配SSE终态胜过迟HTTP错误。收据不修改实际GP/SP/skills，仅正常gold/skills_state合成权威投影更新。
5. 新epoch拒绝旧HTTP、旧epoch和旧stream收据/技能余额投影，不重发、不读恢复。
6. 未知HTTP只经真实LiveConnection触发一次内存只读refresh，unconfirmed保持锁和原余额，后续terminal不覆盖该终态、不重试。
7. 新entry prior_session只展示历史，不当作当前确认或发送许可，不继承当前锁。
8. 390×844视口scrollWidth390，费用与0级说明、确认/取消可见可用；确认/取消在正常滚动后均位于视口内。
9. 正常地图循环实际调用drawImage绘制 `npc/267.png`（119×146）的原光荣石碑图集；实体为醒目标明的合成实体，不宣称原Windows比较。

另跑 `node tests/js/test_skill_learning_ui.js`：19组合成DOM/UI单元测试通过。浏览器测试Python语法解析通过；五张最终截图已人工查看其中窄屏预览和地图石碑截图，文本/按钮未截断。

## 失败原件与归档

- 第01轮：测试错误假设“收起必须取消草稿”；现有统一shell只隐藏，root已确认保留该语义。测试改为重新打开显式取消后验证解锁。
- 第02轮：测试seed完整新快照后，商店选择按正常实现清空；错误直接断言shop-open可用。测试重新选择合成商人再验恢复可用。
- 两次均为harness设置/语义假设问题；无生产前端改动，全部网络guard和cleanup正常。第01/02/03目录各保留当轮 `test-source.py`、report和截图，不覆盖失败原件。

所有未提交产物当前位于 `/Users/jun/.codex/worktrees/t435/lrmm-web/var/t435-skill-learning-browser-01`、`-02`、`-03`。root在里程碑清理前应将三个完整目录归档至 `/Users/jun/Repos/lrmm-web/var/t435-skill-learning-browser/` 下同名目录；每份report含源文件/静态HTTP/截图SHA、console、请求事件、失败traceback与cleanup。产物不提交git；root需在实际归档后记录复制结果及hash核对，不能仅凭本任务单视为已归档。

未验：真实NPC完整多级菜单、真实46/BE/49/A7归属与成本、真正学习和后续SP分配、跨连接服务器持久化/保存、原Windows像素/时序对照。旧epoch/未知恢复均为合成传输，不能替代root实服验收。安全边界是此静态server与浏览器上下文，不宣称OS全网审计。交付后停写；清理worktree/临时分支由root在成果集成、补丁等价、干净及独有材料归档后统一执行。
