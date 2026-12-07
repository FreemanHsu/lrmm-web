# T417 正常技能 SP 分配离线 Chrome 验收

基线 `51d480dd6d6fcc53cfb6bc148f8a0ba5697a0ab7`，独立分支 `codex/t417-skill-allocation-browser`。仅新增 `tests/browser/test_skill_allocation_offline.py` 与本文，无生产修改权；生产缺陷交由 root 修复。本任务不访问18800、游戏连接、SQL或凭据，不修改共享服务或缓存。

## 交付与验证边界

复用 T405 随机回环静态服务和多层传输阻断，正常 index、SkillAllocationUI、LiveConnection、world-player dispatcher、GameplayUI reducer 与共享 paint 均实际运行。仅 `live.post/get` 和 EventSource 由内存 fixture 替换；用户操作走真实工具栏、I 快捷键、select/input 和确认/取消按钮，不直接调用 UI confirm/paint/sync。角色、技能、阈值、SP、SSE、HTTP全部合成，页面有醒目 OFFLINE / SYNTHETIC 标记。46/47仅表示相应的公开 `skills_state` 投影，未生成/解析原包。

运行时先逐字核对生产 web 所有 tracked 文件与指定 `--baseline` commit；随后记录实际静态响应正文与源文件 SHA256，并核对运行结束源未变。默认基线51d480d，修复复验用明确的新基线；主库生成资源只读。测试保留独立静态白名单及服务端写方法/API拒绝、浏览器route/WebSocket阻断、初始化fetch/XHR/WebSocket/sendBeacon禁用与service worker禁止。只允许随机127.0.0.1静态端口，明确排除18800；这是应用层阻断记录，不是OS全局网络审计。

八组必要场景：

1. 正常技能工具栏、I/Shift+I开关；input聚焦不被I劫持；零请求。
2. 零SP、无已学技能、满级选项明确禁用；可信配置不能虚构已学技能。
3. 原合成前像等级1/累计3/可用90：投入1保持等级1；投入13跨至等级3；投入90封顶等级4，实际消费21、少耗69。实际world和列表不变；取消及I关闭未发草稿零POST。预览锁住商店/背包/装备/成长，取消释放；成长预览也锁住技能分配，取消自动重绘解锁。
4. 双击仅一个精确 `{epoch,request_id,skill,points,expected:{level,allocated_sp,skill_points}}` 内存 `/api/skills/allocate`。发送后收起不撤销、不预测；公开46余额89先更新但累计仍3，公开47行累计4再更新，两者均不能代替确认收据。错误ID不确认；匹配SSE confirmed早于HTTP异常，终态不回退、不刷新，兄弟操作自动恢复。
5. 新epoch隔离旧HTTP、旧epoch/旧stream收据及技能投影；无重发或刷新。
6. 390px正常面板无横向溢出；选择框、SP输入及确认/取消按钮正常滚动后可见。
7. 未知HTTP仅触发一次实际LiveConnection.refresh流程（内存state/EventSource）。同epoch history匹配本request优先于latest其他请求；unconfirmed保持锁，迟confirmed不覆盖，零重发。
8. 新entry的prior_session仅显示旧记录，不确认当前操作、不继承锁、不重发。

合计三次内存POST，分别为成功、旧上下文隔离、未知恢复，每次点击意图仅一次；均 `actual_network:false`，不能称为网关调用。无真实48发送、消费、技能升级/拒绝、实服断线或存档验收；服务器会话/纯模型的已有证据由root复用，本任务不重跑默认回归。

## 发现与修复

01运行在51d480d生产web上通过前五组后发现390px横溢：document.scrollWidth=520。02保留同样严格断言至场景末尾，因此完成全部七组非布局场景，唯一失败仍为布局。实际几何定位父LABEL和 `#skill-allocation-select` 均 x29/width491/right520：满级选项长文案撑开原生select。

缺陷已交root，本任务未修改生产CSS。01/02报告原字节保留；02含5张完整技能面板截图及失败视口图，且附精确 `test-source.py`（SHA与当次report一致）。截图人工检查，合成标记与预览/等待/确认/未知文案可见，窄屏截图清楚显示选择框被右界截断。

root在 `db506d7b58dba1a90bb7ebc6d0e17542f98cf5fd` 限制label和select/input的可用宽度后，03复验 **passed**：Chrome `159.0.8154.58`，4.032秒，8组场景全部通过，5张技能面板截图人工查看。390px document.scrollWidth=390，技能面板越界元素为0，select/input宽332px且位于x29；关键按钮正常滚动可见（几何断言容许1px亚像素取整）。page/console错误0、禁止访问尝试0；自有Chrome/随机静态服务已关闭，三次内存HTTP全部结束。

```sh
LRMM_WEB_ROOT=/Users/jun/Repos/lrmm-web/web /Users/jun/Repos/lrmm-web/.venv/bin/python tests/browser/test_skill_allocation_offline.py --baseline db506d7 --output var/t417-skill-allocation-browser-03
```

03证据目录 `var/t417-skill-allocation-browser-03/`：

- `report.json` SHA256 `890535640e9a271f0a65dc600f2f1af6954c85232747507f80aae0e04c9b1c31`。
- 测试自身及 `test-source.py` SHA256 `cf7cde617520c694f83a0f03138e293ca03d9eb618088a86cddc2702912adbf0`。
- 63份source SHA（自身+62实际静态源）、62份实际HTTP响应正文逐一一致；31份tracked web与db506d7逐字一致；全部source运行前后稳定。
- `01-desktop-skill-preview.png`、`02-46-projection-still-pending.png`、`03-sse-confirmed-before-http.png`、`04-narrow-capped-preview.png`、`05-narrow-unknown-readonly.png`；逐图SHA在report内。

Python语法解析与 `git diff --check` 通过。失败轮01/02没有被覆盖，其report SHA如下：

- 01 `6bd75f888303d59c8e2d999139a10a0fdbdc70be14d8ee2bf9f6e675664cef71`。
- 02 `1eb00ab26efd7d3bf727b793db6b01242c61d2268713decf8b57447230d57483`。

## 证据与里程碑清理

本worktree的 `var/t417-skill-allocation-browser-01/` 与 `02/` 是失败证据，不能覆盖或把失败报告改为通过。成功复验材料见上。每份report记录source、实际HTTP响应和截图SHA；新运行还自存 `test-source.py`。

交付后停止写入，root先将必要var报告、截图与源码副本归档并核SHA，再核成果已验收集成、补丁等价/实际集成记录、无未提交或独有未保存成果，按本里程碑规则清理任务树和临时分支。保留main、当前主集成分支、活跃与未验收任务；本任务不删除分支、不改变main推进方式、不推送。
