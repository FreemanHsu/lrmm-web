# T392 · 普通装备9004正常页面验收驱动

2026-12-07。仅编写`tools/check_equipment_live.py`及专属离线测试，未执行live入口、访问18800、读取凭据、SQL、进程或缓存；无提交。root拥有唯一实服操作权。依据CURRENT授权、CONTRACTS末尾装备接口、T385/T390；用户测试服虚拟资产授权有效，工具的root/frozen参数是操作隔离，不新增逐次审批。

驱动正常login→slot0 arlen1707/type0/level200→完整入图新鲜前像→bag中9004槽6预览/取消（零装备POST）→独立单次脱下→资产双证和本次BC03 confirmed→根据实际收据/背包首空落点，选择同完整9004单次穿回→confirmed→正常reload/同步，同两收据零动作→正常logout。只有上述两个装备意图；不自动替换、补偿、重试、导航、战斗、宠物/奖励/商店操作或故障注入。

9004仅要求当前slot6/count1/duration0、合法完整8字段及当前可信profile，option/option_level/synergy/synergy_level均读取fresh值；旧8/10、194/24不作必须值。不匹配输出`needs_current_candidate`，零装备POST，不另选样本。其他资产/黄金/身份/资源/等级/原始宠物record/hash/generation稳定；允许角色真实BC属性/外观，以及出战宠物合法stats/stat_delta投影，不要求HP回满，不将派生投影误报为原始记录损坏。最终要求完整inventory布局恢复，但不宣称全部宠物效果完成。

收据必须完整匹配本次request_id/epoch/actor/源记录、双资产证、stats_observed、confirmed及当次history，另核实际85/8A或8B/BC计数；HTTP成功或旧收据不足。第一步unknown/conflict/timeout/HTTP不明即停止后续装备动作，保留最后公开投影并只做自有连接正常退出。清理二次核epoch/retry/角色/选角身份/Zone数量，只用同一个logout预算，已尝试退出绝不重发，身份替换拒绝清理并报告root_action_required。

root执行前须提交/冻结工具三文件与生产接线，并独立证明实际PID/cwd和loaded commit；脚本不探测/停止/重启进程。`--print-source-digest`仅离线读取源。源记录含全部gateway Python、web JavaScript及导入helper/专属文档；tracked源与指定Git commit逐字核对，忽略的生成JS单独保留SHA和实际HTTP响应SHA，不伪称Git源。实际静态响应字节与本地逐一比较；截图限自己的bag面板，config/token不写报告。fresh-start接受root提供的durable highwater epoch且last_close=null；普通已关闭模式要求指定前次epoch和完整三连接关闭。

root参数模板（本任务未运行）：

```text
.venv/bin/python tools/check_equipment_live.py --exclusive-root-lease \
  --source-commit <完整工具commit> --source-digest <print-source-digest> \
  --loaded-gateway-commit <实际loaded完整commit> \
  --gateway-owner-pid <root独立核PID> --gateway-owner-cwd /Users/jun/Repos/lrmm-web \
  --expected-offline-epoch <fresh GET epoch> --fresh-start --expected-zone-connections 0 \
  --output var/t392-equipment-live-<root指定全新后缀>
```

如果非fresh-start，替换为`--expected-close-epoch <offline-1> --expected-zone-connections 1`。输出目录必须全新、主库var直属且无symlink。报告保存工具/loaded源、实际Chrome/HTTP资源、各步完整资产、各自请求前像及计数、收据/截图/最终关闭和失败原貌。未自行启动capture或读取秘密：原始actualpackets未由本工具保存，报告明确仅公开快照/计数/截图的限制；如网关已有安全原包capture，由root另存关联。不证明SQL保存、下一次登录或崩溃耐久，本任务后由root另安排。

离线测试覆盖白名单/完整源、fresh候选、选角、两个独立意图及unknown阻断、旧收据/单证/缺BC拒绝、实际首空与完整布局恢复、合法宠物投影和身份保护、失败后单次owned cleanup、fresh-start/output边界、生成资源与Git源分离。`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_equipment_live_driver.py -v`：11项通过。首遍有一个测试夹具缺少closes列表而失败，已补齐夹具并重新通过；没有为通过而放宽清理保护。无live验收宣称。

## root首轮实服与工具修正

工具b2a6999/loaded2f19f85实际首轮-01于epoch49入图arlen1707，尚未任何88/89即因完整equipment含合法slot11而报Invalid complete inventory record。真实完整协议范围0–14，普通操作限制1–10；工具误将后者用于完整资产快照校验。root修复容器校验上限14并补充特殊slot11保留/不能被作为普通操作源/slot15拒绝的测试。没有改生产装备权限或测试期望；首次原报告归档evidence/t392-equipment-live-01保持failed，清理正常offline50/close49，唯一三个POST为login/select/logout。提前关闭导致一个静态TargetClosedError保留。下一轮仍须fresh完整前像，不能把首次旧资产替代当前。
