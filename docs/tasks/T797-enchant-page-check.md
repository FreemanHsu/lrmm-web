# T797 · 装备附加属性正常页面离线回归

输入为主库 `2e43fc7` 与 root 当前公共接线。独占 `tests/browser/test_equipment_enchant_offline.py` 及本记录，不提交、不建 worktree、不改共享实现；root 是唯一 Chrome 与实服操作者。

脚本复用 `offline_page.run_page`、正常 `index.html`、生产 `LiveConnection.sync/event` 和 world-player 分发器。历史种子为 T774 `pre_logout`；材料875×2、目标201/5910及全部新delta/收据均显式 synthetic。能力直接读取 `gateway/enchant_profiles.py`，不复制UI实现。

有限覆盖：正常背包两select与按钮可见；201可附加属性不等于type0可穿戴；5910同入口；预览/取消/收起未提交零POST；确认精确唯一意图、完整两源、无乐观资产修改；共享经济/技能/拖放锁和自己确认不死锁；已发送收起不撤销；HTTP不能确认；材料85、C4、目标85的部分证据与三证SSE终态；共用状态文案为附加属性而非整堆移动；同会话完整资产快照不能补造C4、合法当前快照收据恢复；迟到HTTP、旧epoch和旧callback隔离；新epoch未决旧史只读；目标变化失效。三个独立synthetic意图，不重复全套纯模块21组排列。

root执行（需共享源码/资源稳定，目标目录不存在）：

```sh
python3 tests/browser/test_equipment_enchant_offline.py --output var/t797-enchant-browser01
```

产物是 `report.json` 与预览、三证确认、旧史三张正常面板截图。报告记录全部源hash、Chrome版本、网络阻断、检查结果、合成POST及有限refresh计数，沿用共享框架120秒/512请求边界和清理。脚本仅替换内存POST/refresh，网络重连并未执行；快照/generation恢复通过生产入口人工注入。它不验证网关原包解析、真实消费/拒绝/随机结果/保存/Windows外观；原restrict bit6固定成功，随机附加机制仍未支持。

交付状态：脚本已编写，子agent仅做Python syntax compile和差异检查；Chrome执行及截图检查待root。未运行浏览器、实服、SQL、配置、缓存或进程操作。

root实际离线Chrome：var/t797-enchant-browser01，28项通过，4.7秒，source_hashes_stable=true，无控制台/隔离错误，三个资源均关闭。预览与确认截图已root目检；归档docs/evidence/t797-enchant-browser01。这仍是synthetic，无真实附魔/材料消费。
