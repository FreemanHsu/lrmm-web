# T345 — 当前六宠报价只读实服工具准备

本任务只准备工具和离线测试，未访问18800、读取凭据、登录游戏、执行console/SQL或操作网关进程。实际执行仍由root持单一操作权。旧T266-03只证明当时9B/9C查询及资产稳定，不冒充T343新费用验证；不重复奖励、购买、交换、取消或旧恢复实验。

## 当前所需前置输入

- root完成T343 provider与正常支付UI集成，冻结当前HEAD、`--source-digest`及实际`--loaded-gateway-commit`。报价profile必须精确为`t343-original-libm-levels-16-35-38-tax-u8-v1`，不接受任意非空profile。
- root现场证明唯一自有网关、offline/retry0及当前journal watermark。当前计划使用`--fresh-start --expected-offline-epoch <当前值> --expected-zone-connections 0`，无expected-close-epoch；不能拿历史retry1/close31等状态充当前前置。工具不会启动或关闭网关，也不代替root的loaded进程证明。
- 保留既有`--exclusive-root-lease --read-only-service`，再显式加`--verify-current-quotes`；已有来源参数均必填。新模式不是任何收费授权。独立`--print-source-digest`只能离线生成指纹，不能与执行开关组合。
- `--output`仍要求不存在的直接子目录`var/t266-pet-revive-read-<新名称>`；例如以`t345-01`作后缀。保持旧路径限制以复用原工具防护，不覆盖历史报告。
- 专用角色1707120701/slot1/type0，map057、gold0、12背包物品、六个storage1/variant1宠物；固定槽1/2/3/4/5/19及等级16/16/16/38/35/38，全部stats_current、equipment_slots0、有效generation。实际唯一resource28实体及距离仍由当次快照证明，历史119,108只作寻路提示。

以上是执行条件，不是本任务已读取的现场状态。root报告的新鲜offline状态也必须在最终执行前复核，不写死epoch或PID。

## 与历史模式的差异

默认模式保持旧capability `read_only:true`及idle/close三字段精确比较。新模式要求当前capability `read_only:false,single_revive:true`与idle/close `quotes:[]`；服务身份仍是旧七字段，报价不混进服务身份。

新模式沿同一正常登录→选择→必要移动→查询→关闭→退出流程，在查询前点击页面`[data-panel-target="pet-revive-panel"]`导航入口，使默认收起的服务面板可见。没有evaluate修改hidden或制造DOM事件。

收到当前唯一9B/9C后，从实际HTTP snapshot读取六行quotes，核唯一完整槽、当前源generation/level、固定profile及实际service.tax_ratio_raw。独立比对基础值16→1024、35→7247、38→8901与`(B*tax+50)//100`，该算式只作结果断言，不填写网关或页面报价，也不导入provider假冒实际读取。要求每个fee为正、affordable严格false、gold严格0；若实际tax0产生免费报价，按前置不符失败，不点击确认或把免费报价标为余额不足。

界面观察等待上限16×200ms采样，不主动同步或重试查询。只读比对当前epoch/service/quotes、窗口可见、七个选项（占位加六宠）、六行槽/等级/实际费用/“余额不足”、逐行disabled、源选择disabled、确认disabled及无choice。完成后再读实际snapshot确认报价、服务、资产仍稳定。截取原服务面板范围两图，复用原完整来源/实际HTTP静态字节与资产/历史reward保护。

HTTP白名单、单次预算和协议审计均保持不变，`/api/pets/revive/one`永不允许，confirm从不点击，9F出现即失败。实际只允许login/select、最多12次player move、open/close/logout；失败只按原已捕获自身身份关闭，不重试经济操作。

## 报告范围

新模式标识`tool:T345`及`verify_current_quotes:true`，分别记录`current_quote_math_verified`、`insufficient_balance_ui_verified`、`current_quotes`、`current_quote_ui`和`zero_9f_observed`。数学通过而UI失败会保留前者与最后一次UI观察，整体仍failed。

`actual_charge_verified`、`payment_attempted`、`revived`及历史`exact_target_fee_verified`保持false：本任务只验证当前网关报价及正常UI余额不足门禁，不证明实际扣款、BE→A4、复活结果或存档。旧报告不升级为新证据。status=observed仍要求正常结束offline、全资产不变、原reward不变、来源稳定与无请求/页面错误。

## 已执行离线检查

`.venv/bin/python -m unittest discover -s tests/unit -p test_pet_revive_read_live_harness.py`：58项通过（0.149秒）。包括原历史完整序列、新模式同五POST及真实导航入口顺序、CLI显式开关/禁止digest组合、当前模式差异、报价缺失/重复/错源/错价/错profile/非严格bool、tax0拒绝、UI缺项/启用/错误金额、观察失败不点击、不允许支付HTTP与9F。socket、subprocess、真实HTTP、配置读取均由原测试fixture禁止；合成六宠与金额不作为真实证据。

额外执行4个Node离线观察脚本场景：六行正确、确认错误启用、金额错误、缺行；均通过。只提供合成DOM对象，无浏览器/服务器/网络；不重跑T342已有完整离线Chrome表。

任务交付仅修改`tests/browser/test_pet_revive_read_live.py`、`tests/unit/test_pet_revive_read_live_harness.py`与本文件。root负责提交、最终来源冻结和一次当前报价正常UI实服验证；本任务不标D09实际收费或完整复活闭环完成。
