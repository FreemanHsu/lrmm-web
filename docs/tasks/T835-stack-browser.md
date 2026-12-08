# T835 · 普通堆叠族正常页浏览器检查准备

2026-12-09；分派基线 `1ab90a5e`。本任务仅准备现有正常页 driver 并作语法/静态检查，**尚未运行 Chrome，未取得浏览器或实服验收结论**。root 统一集成 T833/T834 后运行。未修改生产、其它 browser driver、共享状态文档、配置或缓存；无 commit/worktree、游戏/API/SQL/凭据/外部网络操作。

## 复用与新增范围

仅扩展 `tests/browser/test_inventory_drag_offline.py`。保留原 native mouse drag 辅助、正常 `index.html`、`offline_page.run_page` 静态 GET 白名单及网络禁止 guard；复用 `test_quickbar_offline.SETUP/HISTORY` 历史世界和既有 transfer driver 的模拟 `live.post` / `live.event` 接法，不另建浏览器驱动。

- 原组整堆预览、Shift 拆分、合并、single swap、取消/折叠/Escape、源变化、快捷栏双 MIME、刷新、移动布局和 pagehide 保留；新增核原组零模拟调用。
- 精确新能力下，仅普通 **319、3705** 两个代表各 native Shift 拆 1、取消、重新选择确认，然后同 item 合回 1；合并先预览取消再确认。断言每次唯一请求和原 transfer API 七字段完整前像，无乐观改背包。
- 四次确认只调用本页模拟 recorder，返回 pending；显式合成 parsed `inventory_delta` 分别投影两槽，仍 pending，随后合成 `inventory_operation` confirmed 才显示成功。均标 OFFLINE/SYNTHETIC，不是实际 83/85、服务器 ACK 或存档证据。
- 319→3705 普通堆跨 ID 拖放不得生成 merge 选择。能力缺失及 `max_count:998` 畸形能力下，319/3705 拆合关闭，旧 3704 拆合仍可预览/取消。
- 同 epoch 能力同步移除取消未发预览；恢复能力不复活旧选择。新族 319 的 prior-session unconfirmed 历史在能力缺失时仍保留、不上锁、不补 ACK；再次能力移除只清新选择，不丢历史。
- 最终恰好四个不同 request_id 的模拟 transfer，零模拟 refresh/retry；输出完整模拟请求、旧历史、原生拖放事件和明确标注的截图。13 项逐项枚举由 T834 JS 单测负责，不逐个跑 Chrome。

## 离线静态检查

`var/t835-review/static_check.py` 仅解析本 driver 的 Python AST，编译 Python，以及抽取 `page.evaluate` / `wait_for_function` / `check` 中 JS 字符串给 `node --check`。F-string 用有限字面值补位作语法检查，不执行脚本、浏览器、页面或网络。报告 `static-report.json` 区分 `actual_browser:false`、`actual_game_server:false`。

```sh
python3 -B var/t835-review/static_check.py
git diff --check -- tests/browser/test_inventory_drag_offline.py docs/tasks/T835-stack-browser.md
```

静态检查通过仅证明 Python/嵌入 JS 语法，不能证明原生拖放、DOM、运行时共享门禁或 root 接线。

本次已执行：Python 编译、74 段嵌入 JS 的 `node --check`、指定文件 `git diff --check` 均 exit0；报告保存在 `var/t835-review/static-report.json`。移交补丁为 `var/t835-review/t835-browser.patch`，仅含本 driver 与本任务文档；共享根目录已直接可见，不需要重复应用。

## root 交付命令与未验边界

确认 T833/T834 已集成、root 的 drag `quantityTarget` 接线及顶层 `inventory_transfer_capability` 就绪，再由 root 在无活跃操作冲突时运行原命令。保留共享 harness 的 `t744-drag-browser-` 新目录前缀，不修改旧报告：

```sh
python3 -B tests/browser/test_inventory_drag_offline.py --output var/t744-drag-browser-t835-01
```

目录必须不存在。预计报告包含原有组及上述新增有限组；Chrome、资源/DOM实际布局、合成事件运行时仍待 root 实跑。真实新族拆1/合1、恢复/保存、拒绝/未决切点、其它编号逐项实样、Windows/touch 对照均不由本任务证明。沿用已有可靠经济与历史验证，不因本 driver 增量重跑所有旧机制。

## root浏览器验收

集成4374580b及根接线工作树，03实际Chrome 65项检查通过，source hashes稳定、错误/禁止网络请求均零，浏览器与静态服务器正常关闭；归档docs/evidence/t835-stack-browser。01源可拖动false，02等待超时：复用quickbar专用fixture在快照后单独quickbar.paint，覆盖非快捷栏物品draggable；正常共享重绘顺序是quickbar后inventoryDrag。根仅在新fixture恢复该顺序并等待源就绪，未放宽生产规则；两个失败报告保留。临时等待语句引号错误在启动前Python语法失败，修正后再运行。纯离线合成结果，不是实服证据。
