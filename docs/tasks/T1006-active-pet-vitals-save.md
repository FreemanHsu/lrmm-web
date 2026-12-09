# T1006 · 活动宠 HP/MP 首次新登录前所选存档前置工具

状态：显式工具与纯离线验证完成，**未执行 SQL、未读取当前离线状态、未登录游戏；未查明运行根因或修复回退**。隔离基线 `1f1707419e389061340a235626849d88d5521300`，分支 `codex/t1006-active-pet-save-probe`。仅改指定工具、新单元测试、本任务及 `var/t1006`。工作树及祖先未发现 AGENTS.md；已读 CURRENT/FEATURES 的活动宠 HP/MP 欠项、T874 任务/研究、三个既有查询/凭据工具及 T995 两份报告与资产核对。

## 问题边界

T874 已证原静态 `SendRefreshSTS` 在发送 BC 前按当时上限夹写 HP/MP；`OnEndGameDBLoad` 逐主人装备刷新在协同成员加入之前。旧 T747 正常退出后重登、随后才读 SQL，不能反推该次 fresh 登录前 DB 已存 HP/MP。T995 641 的普通成功与 644/645 独立加载只接受保护资产；两宠 MP 从完整快照 750 再见 731 的欠项仍在。无需重复广泛原码研究或再消费物品。

新模式只准备一次自有 arlen1707 三个活动槽的数值 SELECT，为 root 另持独占 lease 的“先读当前 DB，再独立 fresh observer”提供前段材料。执行者仍须确认当时实际离线 epoch 与观测顺序；归档的 offline646 不是当前状态证明。这里没有安排或执行后续 observer。

## 固定名单与原 67 依据

不是根据摘要猜名单。工具核两份固定报告中的 `origin.record_hex` 长度120、原 SHA256、storage/slot/resource 与投影一致，复用独立 `asset-reviews` 明确 HP/MP 未被接受为持久化。离线重放还以 `report.raw_sha256` 核解压原包，逐字节匹配 observer 644/645 的六条活动宠原67。

|槽|resource|641 首67 HP/MP|641 退出快照 HP/MP|644 首67 HP/MP|645 首67 HP/MP|645 final_assets HP/MP|
|---|---|---|---|---|---|---|
|0|543|12756 / 295|12776 / 295|12776 / 295|12786 / 295|12796 / 295|
|1|2035|65535 / 712|65535 / 750|65535 / 712|65535 / 712|65535 / 731|
|2|2034|65535 / 712|65535 / 750|65535 / 712|65535 / 712|65535 / 731|

actual05 的包归档从较晚阶段开始，46包没有活动67；其首67由固定报告的原始 origin 记录支持，不能冒称在该 packet archive 重新找到。observer 141包中六条原67分别在行39–41、110–112；记录内偏移0/1为storage/slot，2:4为resource，82:84与84:86为HP/MP，与 `gateway/entry.py` 的14个u16、起点62一致。原67与后续BD投影分开记录，不将自然恢复当保存成功。

固定输入 SHA256（压缩文件按压缩字节固定）：

|文件|SHA256|
|---|---|
|t995-snatcher-actual05/report.json.gz|0229f51b04aefcd415ed48f35b6c1a167a14e01a591a182301e6f467196786f7|
|t995-snatcher-observe01/report.json.gz|b5a93e025a3e8d84068db03888a1a8ca17c61d81f5fc8f507db3b307ecbee570|
|t995-snatcher-observe01/asset-reviews.json.gz|754a9b7c6d90b2e6aea169f0f9fd8427b5c3c8c5759fda0ebceb57ef0dfb0db7|
|t928-pet19-actual02/selected-save-01.json|539a71a0fb0f93c2b821d3babf2e45f3354ce0d56a845d6f55ff662dc5ea831d|

## 字段依据与单次查询

T747 所选存档报告已真实读 `gamedata.u_hench_1` 的 `id_idx/hero_order/monster_type/position/hench_order/hp/mp`，JOIN `gamedata.u_hero` 的 `id_idx/hero_order`，并用 `BINARY name` 精确约束 arlen1707。T928 actual02 selected-save 的 `complete/console_logged_out/source_hashes_stable` 为真，八宠实际行等于 expected，再次读取同字段并包含当前三种resource。复用已证名字及数值范围，没有猜字段、再查schema或改公共transport。

返回12列：上述7个宠字段、slot0/1/2各COUNT、owner COUNT、该owner所有position0的活动总COUNT。所有选择字段用 `COALESCE(...,-1)`，避免NULL令公共纯整数解析静默丢行。SQL只按owner、position0、槽0..2选择，不按resource过滤；Python严格要求槽0/1/2各唯一、resource543/2035/2034、三个槽计数各1、角色计数1、全部活动总数3以及HP/MP均0..65535。`LIMIT 4` 为额外行哨兵；即使额外活动槽不在0..2，活动总COUNT也拒绝。

完整固定 SQL 见下列文本及 `var/t1006/query.sql`，没有任何CLI或报告值插入查询：

```sql
SELECT COALESCE(h.id_idx,-1),COALESCE(h.hero_order,-1),COALESCE(h.monster_type,-1),COALESCE(h.position,-1),COALESCE(h.hench_order,-1),COALESCE(h.hp,-1),COALESCE(h.mp,-1),(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0 AND x.hench_order=0),(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0 AND x.hench_order=1),(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0 AND x.hench_order=2),(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=0),(SELECT COUNT(*) FROM gamedata.u_hench_1 x WHERE x.id_idx=1 AND x.hero_order=0 AND x.position=0) FROM gamedata.u_hench_1 h JOIN gamedata.u_hero c ON c.id_idx=h.id_idx AND c.hero_order=h.hero_order WHERE c.id_idx=1 AND c.hero_order=0 AND BINARY c.name=BINARY 'arlen1707' AND h.position=0 AND h.hench_order IN (0,1,2) ORDER BY h.hench_order LIMIT 4;
```

## 执行门槛与报告边界

以下仅为 root 日后单独授权执行的命令形状，本任务未运行；`CURRENT_EPOCH` 必须来自当时当前状态，不能照抄646：

```text
python3 -B tools/check_pet_stat_selected_save.py --execute --active-pet-vitals \
  --expected-epoch CURRENT_EPOCH --setup-doc LOCAL_SETUP_DOCUMENT \
  --output var/FRESH_DIRECT_FILENAME.json
```

`--active-pet-vitals --help` 不读取归档或凭据、不调用git或offline。省略模式继续原T747固定1318/3704历史路径；其 OWNER、QUERY、inspect、main AST完全保持基线。该兼容路径的原行为不作为新的当前证明。

新模式在独占创建全新直接 `var` 输出后固定源hash并核归档；调用既有 `check_enchant_result_save.offline(expected_epoch)` 在凭据读取之前和唯一query之后检查同一当前epoch。查询抛异常也做后检查；任何缺行/重复/额外槽/错resource/NULL/超界、logout非严格True、后offline不符、固定输入不符或源hash漂移均不complete。没有自动重试、第二次SQL、游戏连接或自动登录。开始时已存在、symlink、嵌套var输出均拒绝，独占创建防覆盖竞争。

报告只复制校验过的数值行与HP/MP、固定来源hash及有限归档对照，不复制diagnostic、console文本、异常正文、私有票据或凭据。`complete` 仅表示这次所选DB字段观察与门槛完成，不证明保存队列已排空、事务一致性、实际载入值、运行内存、夹值分支执行、永久宠身份或完整存档。前后offline检查不能取代root的独占lease与下一次fresh顺序约束。

## 离线验证与产物

`python3 -B -m unittest discover -s tests/unit -p test_active_pet_vitals_save.py -v`：21项通过。凭据、run_fixed_query和offline全部mock；覆盖三槽唯一/resource/计数、0/65535与超界、NULL/布尔/浮点/字符串、查询异常/脱敏、前后offline、logout严格True、旧文件与路径、源漂移/消失、固定归档不符、import/两种help无外部动作、原历史行与四AST不回归。

第一次测试夹具把macOS `/var` 临时路径与resolve后的 `/private/var` 比较，误触直接var守卫；只修测试ROOT.resolve后通过，原失败日志保留 `unit-01-fixture-path-failure.log`，未改成passed。最终日志 `unit.log`。`offline-review.py/json` 为固定归档原67重放，`query.sql` 是未执行的固定文本。没有改或读取配置凭据、网络/SQL/Chrome/运行进程/账号/实服/原EXE，没有主库或公共cache写入，也未开子代理。

## 下一步最低证据差

若 root 决定安排：在正常离线且持独占lease时记录一次当前DB三槽HP/MP，然后在没有其他会话介入的同段证据中取得下一次fresh登录第一BC与原67，保留原事件及准确顺序。DB较高而第一次BC较低可以先区分“观察时DB已经低值”与“加载段发生降低”；**仍不能证明读数已越过保存队列屏障，或这就是该次SQL载入输入，更不能仅凭它证明特定机器指令已执行**。精确根因还缺同次实际载入HP/MP、夹值入口/出口值及运行镜像匹配。条件不足便保留欠项，不消费药、不扩展driver、不重复普通退出实验。
