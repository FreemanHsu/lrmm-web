# T397 · 受伤后普通HP药水的最短实证方案

状态：离线文档交付，待root调度；未运行实服、浏览器、SQL、凭据helper、进程或缓存操作；未改生产/工具/测试、未提交。任务基线 `baff88fb5ad39cc9940476a1cd586bac9331d923`。唯一写入本文；不改变正在进行的T395冻结和验收。已读CURRENT、CONTRACTS、FEATURES及下列相关实现/既有证据。

## 结论与边界

推荐在T395正常重登验收结束后，复用已有登录/选角/背包流程，fresh确认角色确实缺HP时只点一次普通3704使用按钮；核对真实HP更新、源槽恰减1、单次84及正常退出。若fresh已满血，零药水发送并记录前件不成立，不为本任务重复穿脱、制造伤害或重做地图研究。只有此具体前件阻碍闭环时，再由root安排普通玩法获取缺HP状态。

root在本文交付前补充T395-01实测：epoch53入图66为HP37609，125ms后真实 `BD030a2b93` 更新为37675；工具因被动HP差异停止，原报告failed保留，正常退出offline54/close53。9004、布局、GP、八宠匹配，root另行归档原包解释，不重做装备。此条来自root消息，本文没有自行读取尚未归档的T395报告。**新药水驱动必须接受发送前权威被动HP更新；应在真正发送前fresh采集HP/max及源记录，而非锁死入图HP或T392值。** 若发送时为37675/39543，则预期净差1868；仍以当时实际值为准。自然HP更新已经真实发生，不能断言等待期间绝无回血。

已可靠覆盖的满血消耗、防重、旧epoch拒绝、取消、刷新、首HP包后断线不重发、正常重登及药水数量SQL保存直接复用。此次不另耗第二瓶重复故障实验，不为阶段报告设置新审批节点。用户已授权测试服虚拟资产使用；仍只有root拥有实服/SQL/凭据/进程操作权。

## 可信依据和本次预期

| 证据 | 可复用结论 |
| --- | --- |
| `docs/research/hp-item-use.md`、`docs/evidence/current-server-fingerprint.json` | 已定位原客户端三字节请求及匹配服务端HP算术；不重跑反汇编或全量目录调查。研究中“建议满血本地阻止”未被采用，实际规则以CONTRACTS和当前实现为准。 |
| `docs/evidence/t011-hp-item-server-data.json` | 2026-12-06实读3704效果 `(1,10,65535)`，普通type2、maxCnt999、要求0、equip_type0、duration_type0、restrict_type262；不是旧字段32767。是该时点配置证明，不是未来配置永不变证明。 |
| `docs/evidence/t013-hp-live.json`、同名PNG | de4af93真实Chrome单次满HP39543→39543，988→987，取消/过期选择/同ID/刷新/重登/旧epoch通过。 |
| `docs/evidence/t013-hp-recovery.json` | 第二瓶收到真实 `bd030a779a` 后、尚未应用减量时断开自有连接，重登987→986，累计84仅1次，后续正常重登仍986。不是浏览器故障样本，也不覆盖所有断线边界。 |
| `docs/evidence/t013-hp-sql.json` | 正常下线后固定SELECT的30条物品ID/容器/槽/数量匹配；不证明HP数据库字段保存。 |
| `docs/evidence/t392-equipment-live-02/report.json` | SHA `e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c`；after_public HP37609/max39543，普通3704槽18×986、五附加属性0，GP4172224835；slot0/arlen1707/type0/lv200、111/(176,116)。实际9004穿回没有补满HP。仅历史前件，不能覆盖T395和用药前fresh状态。 |

已核算术为 `min(min(hp+65535,65535),max_hp)`，有效战斗HP为u16。因此有效且无同期战斗/回血/属性变更时，一瓶应到当次max_hp，净增加 `max_hp-hp`。**只有fresh仍为37609/39543且18×986时**，具体预期才是HP39543、净+1934、槽18×985；若fresh不同，以实际前态计算并留证，不能把历史数字写死为当前事实。GP、位置、装备和其它物品不应因该药水变化。

## 正常玩家入口与确认契约

- 当前正常入口：`tools/check_equipment_reentry.py:291`起的 `#character-login` → `#character-selection input[type="radio"][value="0"]` → “进入游戏” → `[data-panel-target="bag-panel"]`。检查所选角色身份和epoch；不是直接调用旧自动入图入口。
- 背包中 `#bag-grid [data-slot="18"]` 选择当前完整记录，`#inventory-use-hp` 点击一次。`web/gameplay-ui.js:169`、`:193`，`web/index.html`现有按钮；选择提示明确满血也会消耗。这里没有额外确认弹窗，点击“使用”就是发送；`#inventory-cancel`仅取消发送前选择。
- 实际HTTP输入为 `POST /api/inventory/use-hp`，JSON `{epoch,request_id,source_slot,expected}`；`expected`必须等于fresh完整八字段 `{slot,item,count,option,option_level,duration,synergy,synergy_level}`。UI生成唯一UUID，`GameplayUI.post`携带epoch。不要另行提供目标或数量，也不要复用旧expected。
- `gateway/consumables.py`固定ID3704/普通五属性0、数量1、角色3；slot18正文为 `84 12 03`。`gateway/standalone.py:677`的 `move_inventory(...,'use_hp')`执行会话/锁/完整记录/有效HP校验，`:716`起 `submit_economic`发送；本地发送不是成功。
- `gateway/standalone.py:643`、`:654`先按权威库存/角色HP观察；`HpItemUse.observe`、`observe_hp`须源槽恰减1且收到角色HP才confirmed，允许顺序颠倒和同值HP。普通预期反馈为 `BD 03 0A hp:u16LE` 和源槽85。单独HP、单独数量或HTTP200不能当完整确认，计数器不能证明原包顺序。
- `web/gameplay-ui.js:77`确认提示“服务器已确认消耗1瓶HP药水，生命值已同步”；数量与HP必须同时核网页和当前权威状态。无事务ID，安静窗口的观察结果支持净回血样本，不声称排除所有不可观测因果。
- 当前离线覆盖可直接引用 `tests/unit/test_consumables.py`、`tests/unit/test_hp_session.py`：双观察/逆序/无关宠HP/严格普通记录/最后一瓶/死亡未知HP/共享锁与ID/超时重认证不重发；T015六问题修复与后续guard规则见 `docs/tasks/T015-hp-review.md`、CONTRACTS。没有代码变动理由时不为本任务重跑整套回归。

## 驱动复用及精确接口

**已有专用脚本不宜直接执行。** `tests/browser/test_hp_item.py`只有环境变量 `LRMM_CHROME`、无CLI，历史命令为 `.venv/bin/python tests/browser/test_hp_item.py`，固定写 `var/hp-live`。它用 `#live-connect`等待自动ready、未打开现隐藏bag、未要求前态受伤，输出会覆盖旧路径，且会再跑取消/坏expected/重复ID/刷新/重登。它的“单击use→确认→恰减1→HP=max→84增1”的核心断言可复用，不能把原脚本当当前即可运行的一次受伤验证。

`tests/browser/test_hp_recovery.py`同样无CLI、固定 `var/hp-recovery`，会自行创建连接并耗另一瓶；本次不运行。其历史故障证据已经足够，除非root发现具体回归再另行调度。

最少适配是新建一个root另行分派的薄驱动，借用 `tools/check_equipment_live.py` 的 `owner`、`lobby`、`public_assets`、`validate_closed` 和当前UI入口，加入一条固定use-hp POST预算及fresh受伤前件，使用新的独立输出目录。**现有T392/T395完整Run、Budget、audit不能直接当药水驱动**：它们固定装备或只读POST预算/原有资产不变条件，会正确阻止药水。T395还固定T392资产/历史收据，不可在消耗后原样作为药水重登验收。本文只提出适配点，不新增该工具、不替root执行。

现T392/T395可借用的root运行接口名称为：`--exclusive-root-lease --source-commit FULL_COMMIT --source-digest DIGEST --loaded-gateway-commit LOADED_COMMIT --gateway-owner-pid PID --gateway-owner-cwd /Users/jun/Repos/lrmm-web --expected-offline-epoch N --expected-close-epoch N --expected-zone-connections N --output FRESH_DIR`；`--print-source-digest`离线。参数值必须root fresh核实，不能抄本文历史状态。新薄驱动若采用此接口，先由root分派/审查后才有可执行命令；不存在已交付的 `check_injured_potion.py`。

## 一次操作的验收顺序

1. 等T395完全退出且root归档其有限结果/失败原因（不要求原failed报告变passed），root取得fresh offline/完整close及唯一操作权，固定当前source、loaded来源、工具和输出；正常登录/选slot0。留完整前态、正常地图/背包/HP截图。要求ready、本人身份匹配、`0<hp<max_hp<=65535`、当前普通3704完整源记录有效且count>0，安静窗口没有战斗、技能、移动或其它经济操作。发送前被动HP更新应投影并重取前像；若已满则零发送。T392历史20背包/11装备只是参考，所有未知实际差异先解释。
2. 正常背包选槽18（若当前不在18则停止本固定样本，不猜目标），发送一次使用。观察该request_id的confirmed和实际HP/数量。应只新增一次 `zone:send:132`；若root既有非认证白名单原包观察可复用，保存本次BD/85关联序列，否则明确只证明快照与计数，不用日志猜包序。禁止新增无限制原包抓取。
3. 记录前后完整资产、GP、角色HP/max/stats及宠物，源槽count恰-1、其它普通字段保持；计时字段逐项记录变化，不沿用旧脚本一律丢弃duration的比较。装备槽11仍保留，不误用1–10上限。网页显示实际恢复及数量；留使用后截图。无需再发同ID请求或耗药演示异常。
4. 正常退出并核三连接close完成，写明结果和范围。若超时/partial/HTTP不明，停在一次尝试，等待既有权威重同步，留前后状态及累计84；不得再点use、回滚数量或购买补数。没有完整确认仍可记录服务器实际数量/HP，但不倒填本次confirmed。
5. 新用药的正常保存可在下一次已有计划的正常重登顺带读取完整状态、核count与HP，不必仅为重复旧恢复证明立即增加会话。若本里程碑要报告“此瓶已保存”，则补一次正常logout→login/select→只读核对→logout，零经济POST；不能把T013保存证据说成新一瓶保存实证。跨entry元数据和free_points投影缺口沿T395已解释边界，不填假值。

需要独立物品数量SQL时，可直接复用现有 `tools/check_inventory_save.py`，只由root在正常下线后执行，精确接口如下（占位参数不是实际凭据）：

```sh
.venv/bin/python tools/check_inventory_save.py \
  --setup-doc ROOT_PRIVATE_SETUP_PATH \
  --report NEW_PASSED_OFFLINE_REPORT_JSON \
  --output NEW_FRESH_SQL_REPORT_JSON
```

它要求报告 `status='passed'`、`ended_offline=true`，`steps`中最后一个非空`inventory`为期望；固定只读查询为 `SELECT item_idx,socket_type,socket_num,count FROM gamedata.u_item WHERE id_idx=1 AND hero_order=0 ORDER BY socket_type,socket_num;`。新报告格式若为T392/T395的`status='observed'`/`after_public`则不能原样输入，不得为让helper通过而改写旧报告：仅从已验收新报告生成明确来源SHA的适配输入，或另行分派适配器。此helper不硬编码30行，会比较当前完整行数；仅四字段，不核HP/金币/serial/附加或完整存档。凭据只经已有helper内存，不进argv内容、stdout、报告或截图；本文未读取凭据文件。

## 尚未关闭的具体未知点

- root已报告T395短暂观察37675/39543，未来发送时是否仍缺HP仍只由fresh观察回答；前态固定在发送边界，不能复用入图值。若发送后还有同期自然回血，只报告实际净变化和双确认，不将全部净量强归因药水。
- 受伤情况下这一次实际HP/max与净增加、源减1及页面反馈；这是本次核心缺口。
- 若要给本次新消耗“持久化已验”结论，仍须本次后态的正常重登或选定SQL证据；旧结果不能替代新结果。SQL HP字段映射并非本任务必要前件，不扩数据库研究。
- 真实服务器地图/状态拒绝、最后一瓶、其它物品/宠物目标、长时故障及全部因果归属仍未覆盖；不借本次单样本扩大结论。

交付后停写，无独立分支/worktree或var产物；本任务无可清理工作树。里程碑由root统一归档本报告及后续真实证据，并按既有规则安全清理其它已验收任务。
