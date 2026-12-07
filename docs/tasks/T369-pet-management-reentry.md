# T369 正常收回后的只读重登入图验收工具

状态：**工具与离线测试完成，未执行实服。** 唯一开发根 `/Users/jun/Repos/lrmm-web`；开始时核共同提交 `1cf75688f44e65dc8b3e4fa0d661f448e6a09c5c`。本任务只写本文、新浏览器工具和对应新单元测试，不提交、不改公共文件或缓存。主 agent 负责集成、冻结、实服单一操作权及后续报告。

## 固定前像及完整记录规则

前像固定为 `docs/evidence/t359-pet-management-live-01/report.json`，完整文件 SHA-256：
`480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0`。
使用其中 `after_public`；其 epoch41，槽0=208/lv16/variant0/HP121/MP35，其他五宠位于2/3/4/5/19，12背包、8115×9、GP0、装备空。后来的工具/UI变化不重写历史报告，也不要求历史实际HTTP字节等于当前UI。

已直接核前像槽0为**新收到的完整67**：`provenance=packet`、`projection_revision=0`、`generation=9`，完整120B原文和 `raw_hash=2479867893ce2394a26078d0e6105f2340a1133572515ccbb00a0674a7096298` 一致。召唤阶段的 `0:0` 是继承原槽1 origin 的 BC 派生视图；不能拿它当新67。T359收回后的67已经提供新槽0 origin，因此本次不使用 T215 的旧槽1 A4复活字节修正，也不生成新包或改状态过断言。

`stable_public` 对双方每一宠重新解析真实120B，验证全部公开投影、origin/hash和槽位一致，再仅删除副本中的 generation。比较还只忽略 epoch 和 player.entity_id；完整玩家、位置、HP/MP、背包全字段、技能、任务、屏障及六只宠的全部120B均相同才通过。generation/entity_id/hash不是永久身份。

T270已说明 record92..99 为宠物自身时效；T359从原槽1到新收回67的96..98实际改变。因此不能将召唤前原文与收回后原文混为同一个快照。本次比较是**收回后真实67→正常新入图真实67**，仍严格保留92..99，不借T270“转换确认允许改变”而给重登比较任意豁免。若实际重登有时效或其他差异，完整真实记录先保存，报告保持 failed，主 agent 再就具体未知点核验，不能放宽后冒充本次通过。

## 正常路径与安全边界

复用现有固定账号保护、全旧角色行摘要、正常选角slot1/type0/name1707120701、原reward墓碑读取、源码/实际HTTP字节冻结、有界state GET及正常UI点击。只允许正常 `/api/login`、`/api/characters/select`、`/api/logout` 三个POST；打开自身宠物面板后截图和核完整UI状态，不选择/确认宠物操作。无召唤、收回、C3、移动、战斗、奖励、恢复注入、resync、自动重登；已验reload和105秒静默不重跑。

本工具只接受正常完成关闭的 offline epoch≥42、close=offline−1、retry0、1个Zone归属；没有fresh-start或替代重连桥。历史PID55097/父55091/session60411只是归属记录，不是当前运行证明。主 agent 运行前核实际参数、loaded gateway和独占权；工具不查询进程、SSH、SQL或读取凭据。

异常先保存 `last_owned_observation`（含未ready的本角色真实公开字段）；ready时先保存 `last_public` 再比较，离线时先保存 `last_terminal_state` 再验证关闭。清理直接复用 T359 的同owner核对和共享 `reward.cleanup_owned`，沿用4MiB config上限、config前后两次归属核对、logout/cancel共享一个关闭预算。预算在发送前占用，发送不明不重发，替换epoch/retry/角色/地图不收养为新会话。清理失败明确 `root_action_required`，清理成功也不将原failed改成observed。

成功仅表示实际正常重登入图观察到匹配资产和完整正常关闭；不是SQL保存、原子持久性或永久宠物身份验证。

## 报告与后续只读保存检查接口

`pinned_prior(raw=None)` 离线读取固定SHA前像；`compare_reentry(prior,current)` 纯比较；`validate_report(report)` 离线语义验证且仅读取固定历史报告，调用者必须另核实际T369报告文件SHA，不能靠字典声明实际运行。

报告保留 `prior_after_public`、`reentry_public`、`last_public`、`comparison`、`reentry_context`、`original_receipt_before/last`、原reward SHA前后、`requests/responses/steps/closes`、`last_terminal_state`、完整源码冻结与实际HTTP资源摘要。`status=observed` 必须通过最终 `validate_report`，失败报告不可交给后续保存工具冒充正常验收。

## root实际命令模板（本任务未执行）

先集成三个新文件并保持工作树冻结。若fresh GET仍证明 offline42/retry0、last_close41完整三连接，且实际loaded源码仍为下列529347e，则可使用下面完整命令。任何值变化由root用实际新证据调整；不能照抄历史PID或伪造状态。此命令不重启网关、不运行SQL。

```sh
cd /Users/jun/Repos/lrmm-web
T369_SOURCE_COMMIT=$(git rev-parse HEAD)
T369_SOURCE_DIGEST=$(.venv/bin/python -B tests/browser/test_pet_management_reentry_live.py --print-source-digest)
.venv/bin/python -B tests/browser/test_pet_management_reentry_live.py \
  --exclusive-root-lease --allow-passive-reentry \
  --source-commit "$T369_SOURCE_COMMIT" \
  --source-digest "$T369_SOURCE_DIGEST" \
  --loaded-gateway-commit 529347ed8eddb6791230c72d3bd002e22e59ca96 \
  --expected-offline-epoch 42 --expected-close-epoch 41 \
  --expected-zone-connections 1 \
  --output var/t369-pet-management-reentry-live-01
```

输出必须不存在。CLI没有消费/恢复授权开关；以上开关仅记录root原有操作权，不增加任何授权。import、`--help`、`--print-source-digest` 均不启动会话。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p test_pet_management_reentry_harness.py -v`：15项通过；包括六宠共720处单字节变化（重解析且自洽hash也拒绝）、全部资产字段/屏障、派生视图拒绝、异常前像保留、config前后owner变化、>64KiB合法config、单次关闭/发送不明不重发、failed不升级，以及完整合成正常DOM login→slot1 select→自身宠物面板→logout（三POST、无reload或静默等待）。单测禁止真实socket、进程、凭据/运行文件访问；合成路径不生成实服报告。

首次测试3项失败来自借用的旧FakeOpener不支持state GET；已更换本测试内明确GET/config/POST的离线模拟，产品及共享helper未改。最终结果不累加重复运行。管理工具匹配回归 `test_pet_management*py` 共49项通过（含本任务15项）；旧 `test_pet_pocket_swap_reentry_driver.py` 45项通过。离线 `--help`、`--print-source-digest` 及 `git diff --check` 均通过。源码摘要应在root集成并冻结最终文档后重算；本任务没有实际浏览器/实服/SQL验收。

root已审完整public比较、正常DOM三POST、guard/预算与异常最后观测，15项新工具tests复跑0.767秒通过。T368静态UI已集成，不要求T359旧网页字节与当前一致；历史源按82ca3d8独立校验，本次使用新冻结源。运行前root继续核当前offline42/close41及loaded529347e，未预先宣称实服成功。
