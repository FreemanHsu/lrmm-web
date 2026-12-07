# T227 — 057 复活 NPC 的五个固定客户端资源

2026-12-07；root 分派基线 `5280b0e`（分派声明，未运行 Git）。已读 README、CURRENT、CONTRACTS、T219/T220、真实通过的 `docs/evidence/t220-pet-revive-deployment-03.json`、`tools/build_npc_assets.py` 及现有 NPC 目录/名称/服务策略机制。独占本报告与 `tools/research_revive_npc_resources.py`；研究完成，停写待 root 验收。

## 结论

**固定五个 SCT 均存在；16、17、28 的客户端 `menu_type=4`，原菜单首项是“恢复宠物”；1348、1420 的客户端 `menu_type=51`，没有菜单正文，不能因 DB type4 而纳入复活服务。** 最小静态政策候选为地图057的资源16/17/28，仅服务打开 mode0；没有当前 kind5 实体索引、实时税值、费用、可达性或已启用服务证据。

本轮对原客户端仅只读下列五个精确文件，不枚举目录、不读别的版本、不读 N0001 或以资源1代替。未读 EXE/INA/AN、账号配置、秘密、system.dat；没有生产/公共目录/缓存/Git/联网/console/SQL/游戏/进程操作，也没有执行原程序。

## 五个文件与数据库配置分开记录

固定目录：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/`。下表出生格仅来自 T220-03 的历史真实 DB 配置观察，不是当次网络实体位置。五行 DB `type=4`、`birth_zone_idx=57`；该证据 SHA256 为 `a217df6263b40a8c23be6ae09395ab77054d2a7128cd77627c0bcf4fe603eb29`。

|资源/精确文件|存在/字节|DB出生格|客户端原名|menu_type|首行图像字段→文件基名|结论|
|---|---|---|---|---|---|---|
|16 / N0016.sct|是 / 692|(152,42)|合成助手|4|3 → np003|静态服务候选|
|17 / N0017.sct|是 / 581|(152,155)|合成助手|4|3 → np003|静态服务候选|
|28 / N0028.sct|是 / 125|(119,108)|恢复宠物|4|3 → np003|静态服务候选|
|1348 / N1348.sct|是 / 28|(150,93)|兽的力量|51|618 → np618|DB/客户端菜单类型冲突，暂不开放复活入口|
|1420 / N1420.sct|是 / 30|(148,93)|昆虫的力量|51|620 → np620|DB/客户端菜单类型冲突，暂不开放复活入口|

`np%03d` 是现有已审 NPC 构建器记录的文件名规则；本轮只核首行映射，不证明对应 `.ina/.an` 存在、SHA、可解析或可显示。没有从资源28误选 `np028`：资源28的实际首行是3，NPC383才是既有 `np028` 审核对象。

|精确文件|原加密文件 SHA256|
|---|---|
|N0016.sct|`188286fd7d8d33474513f5ebb04b2c50aa48fe176c8ff50cea2329d443178914`|
|N0017.sct|`a3118879511c898cc9805bd878e4111d60b79703b2903cde875d2de6e254b93e`|
|N0028.sct|`fde02623c2873603aaf4d7ef114ccdf7e1b8c8e643b7dbefd05eeecd3c5a3e6b`|
|N1348.sct|`01c54260a997479eb0a6c1870efe66cf3b4a2558418ccd2ee26a9638d0eca381`|
|N1420.sct|`4f2703a3f06567c8c8e68a66626e4ab0414ffb85b157308d9fb0d7e70acf7d90`|

首行原文如下，以 `\t` 显示实际 TAB，以 `\r\n` 显示实际行尾；不 trim 名称、不替换正文：

```text
16\t合成助手\t3\t5\t0\t4\t8\r\n
17\t合成助手\t3\t5\t0\t4\t7\r\n
28\t恢复宠物\t3\t5\t0\t4\t1\r\n
1348\t兽的力量\t618\t0\t0\t51\t0\r\n
1420\t昆虫的力量\t620\t0\t0\t51\t0\r\n
```

首行七列保留为 resource/name/sprite/loop_delay_flag/raw_field4/menu_type/正文数；`loop_delay_flag` 沿现有构建器命名，值5不自行改成毫秒。16/17/28 分别有8/7/1条正文和1条菜单；1348/1420各仅首行。这里正文数与行数相符是五文件观察，不扩大成所有 SCT 的通用格式结论。

## 原菜单文本与正文

每条正文及菜单在首列后均带六个空 TAB 列和 CRLF；工具归档完整1456B密文、完整解密原文及各自 SHA，保留引号、空格、`@` 和原错字。原菜单首列是：

|文件|菜单原文|
|---|---|
|N0016.sct|`恢复宠物@合成@确认合成技巧@宠物名变更@销售宠物`|
|N0017.sct|`恢复宠物@合成@确认合成技巧@宠物更名@销售宠物`|
|N0028.sct|`恢复宠物@合成@确认合成技巧@宠物名变更@销售宠物`|
|N1348.sct|无菜单行|
|N1420.sct|无菜单行|

三份兼容文件的恢复服务都是菜单零基 index0。17第四项原文确实是“宠物更名”，不统一改写成“宠物名变更”。五项文本存在不等于五项服务获准；本研究只关联 T219 的 type4/index0→`9B npc 00`。

直接关联恢复服务的正文原文：16第7条“和怪物作战时丢失了宠物，不要太伤心了。为什么？因为我可以让死掉的宠物复活”；17第6条“选择栏点击恢复宠物，恢复已石化的宠物”；28唯一正文“由于怪物的袭击，很多人牺牲了。你也要小心”。完整正文可用下列 `--excerpts` 在仓库内查看，不需重读客户端。原文也没有当前税、精确收费或免费承诺。

## 现有目录机制的接入边界

`tools/build_npc_assets.py` 的 `VERIFIED` 仅有383；每个资源须审核 SCT/INA/AN 指纹，输出 `NPC_ASSETS['npc:<resource>']`，与怪物数字 key 分离。`web/npc-ui.js` 从该目录取原名，`web/gameplay-ui.js` kind5只取 `npc:<resource>`。`tools/build_gameplay_assets.py` 的 GAME_CATALOG 仅构建 items/monsters，不能当 NPC 名称或类型目录。

当前 `parse_npc()` 要求整个 SCT **恰一行**，适合已有383，但16/17/28分别有10/9/3行。未来若为这三者导出图像，不能直接塞入 VERIFIED 就宣称可构建；需单独审核适用的多行首行解析、对应 np003 的 INA/AN 和像素。1348/1420虽是一行，也没有通过 VERIFIED；无论是否能解析首行都不能解决 menu_type 冲突。本任务未修改 parser、VERIFIED、目录或缓存。

`gateway/npc_policy.py` 是 A6/A7 的 Lua 对话策略，不承接 type4 恢复窗口；`gateway/shop_session.py` 仅是 type2 普通商店策略。复活应保持独立 service，不能把这三项加到普通 shop 或 A7 choices。T219 已证明 mode0 成功服务回复严格4B `9C npc 00 tax`，与商品目录解析不同；T222/T224 纯 codec/状态不会自行授予服务权限。

## 可接入的最小政策候选

以下是供 root 后续适配器实现的**静态候选数据**，本轮没有修改生产，也没有发送9B/9F：

```python
REVIVE_CANDIDATES = {
    16: {'map': '057', 'service': 'pet_revive', 'menu_type': 4,
         'server_type': 4, 'mode': 0, 'name': '合成助手'},
    17: {'map': '057', 'service': 'pet_revive', 'menu_type': 4,
         'server_type': 4, 'mode': 0, 'name': '合成助手'},
    28: {'map': '057', 'service': 'pet_revive', 'menu_type': 4,
         'server_type': 4, 'mode': 0, 'name': '恢复宠物'},
}
# basis: T220-03 DB configuration + T227 exact SCT + T219 dispatch
# open-only candidate; no current entity, tax, quote or revive permission implied.
```

未来发送前仍须取得同一当前 ready/epoch/client/world/zone/entry 中真实 kind5 的索引0..63、resource匹配、实际地图057、角色活着、权威16格范围及共享互斥。DB idx16/17/28是资源号，绝不能直接作为网络 `npc:u8`；出生格只作历史证据，不替代当前实体格或距离证明。开窗只发 mode0，关窗本地处理；唯一 pending 按 service 路由9C，严格身份和4B回复后取得新鲜 `tax_ratio_raw`。这些条件不是本轮已观察事实。

最窄后续一次只读服务样本可由 root 在实际可见的候选中选择资源28，因为原名直接对应服务；这是便于选择的建议，不断言它当前存在、比其它目标更近或已可达。16/17同样有 index0 原文证据，不能仅因名字叫“合成助手”误排，也不开放其它四项。

## 未决资源与未验证范围

- 1348/1420：DB type4 与本客户端 menu_type51冲突，不能猜是哪一版本、改表、改 SCT、借用资源1或强行按 type4 分派。现有有限证据不足以确定冲突原因；保持排除，后续若需要由 root 另行定界调查。
- np003/np618/np620：只有首行名称映射，源图像未读取/核验，没有图集或浏览器/Windows视觉验收。已有383图像不能借用。
- 16/17/28：静态映射已核，当前实体、税回复、费用精度、实际目标宠物/等级、余额、支付许可、9F/BE/A4、保存/重登、召唤均未验证。T220映像匹配不证明已加载NPC配置；本任务没有把它升级为该结论。
- 缺失文件：本次五个都存在，缺失集合为空。工具后续 full-source 遇固定文件缺失逐项报告 `missing` 并非零退出；不找替代路径，也不把缺失当类型冲突或通过。

## 可复验归档与实际验证

工具默认只读仓库中的自身归档、cipher table 和固定 T220-03 证据；没有隐式读取原客户端。`--full-source` 才只读固定五文件，每个读取上限65536B；无任意路径参数、glob、输出写入或源码替代。按已有 `protocol.crypt(raw,123,TABLE[500])` 解密，strict GB18030及编码回环核对；校验完整密文/明文 SHA、七列首行、资源身份、正文/菜单行形状和候选/冲突集合。

归档 canonical UTF-8 JSON SHA256：`edb3eedc546a6af4491fb26a506f93182a599a2095b0d42fc474f79fa54f2d38`；五文件完整密文共1456B。归档校验只能复验已保留观察；full-source通过才说明当前固定源与它一致。任何模式都不是实服验收。

```sh
python3 -B tools/research_revive_npc_resources.py --archive-only
python3 -B tools/research_revive_npc_resources.py --full-source
python3 -B tools/research_revive_npc_resources.py --excerpts
```

实际运行前两条均 PASS：候选 `[16,17,28]`，菜单类型冲突 `[1348,1420]`，missing `[]`；五份源 SHA及1456B归档一致。没有运行生产测试或任何真实服务调用。有限资源研究完成，待 root 独立验收。

Root核五文件full-source及1456B归档通过。1348/1420仅从当前复活白名单候选暂排除，冲突仍是全客户端范围内待解释差异，不标本环境不可用、不移除完整复现目标。
