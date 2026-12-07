# T546 当前057商人90目录与权威移动

基线0df7aaa，四个新增文件；子agent只离线实现，root独占实际执行。复用T539/T541归档report、root proof、terminal145完整SHA及T439生产桥、正常退出、独占自有SSH转发wrapper。只接受offline145/close144/retry1、registry145ready和fresh var/t546-*；逐源Git/current、HEAD/digest预检，含既有navigation.js和cipher-table.json；实际当前碰撞图随完整state保留。help/digest/preflight不构造桥、不读registry或凭据、不创建输出、不联网。

单独登录146，显式slot2/name1707120702/type0，完整66/六67/68和T539 before_normal_close完整资产相符；原两个角色完整02行保护。初始057/[75,91]，9100GP、六宠fullraw、背包/装备/技能/任务均严格；仅新entity_id和服务器位置允许变化，clock/当前实体/碰撞属于实时观察。MP、HP、宠raw等其它变化失败停止，不自动补救。仓库空库/4199999900GP引用T539/T541前态，本探针零F7，不宣称新仓库读取。

实际当前kind5/resource90唯一实体才可打开。100,104只作为尚未看到实体时的有界寻路提示，不注入NPC或位置。复用web/navigation.js的find/findNative、生产当前flags，057局部70..110/80..114内最多16个短移动，每段最多8个native步；仅生产/api/move→72，下一段起点用收到的cell。1秒节流不推断到达，范围由生产reported_near的权威cell/target及16格完整边界决定，已在范围则零移动。75/76原文和每段前后motion保留；地图转换、意外重连、缺反馈/无进展都停止。

一个fresh UUID单9B mode0，完整原始9C和所有wire-order slot/kind/resource/base_price/tax_ratio保存，重复行/未知kind/零价不归一化，也不授予购买资格。零9D/9E/F7、零买卖取款/宠物操作；收到目录后只本地close并正常close146/offline147/retry0。报告完整前后state、发送预算、归档pins和正常退出；只保留66/67/68/75/76/9C非认证原文，其余不保存raw。源变化或cleanup不完整则失败。wrapper只关闭自己ControlPath的四转发；root现场另核五端口释放，不能把预检声明当操作系统实测。

root集成后用当时HEAD/digest，不pin未来结果：

```sh
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_shop90_catalog_current.sh --print-source-digest
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_shop90_catalog_current.sh --preflight-only \
  --exclusive-root-lease --allow-one-real-catalog --gateway-stopped --stopped-gateway-pid 99080 \
  --source-commit CURRENT_INTEGRATED_HEAD --source-digest PRINTED_DIGEST \
  --offline-state docs/evidence/t539-offline-final-state.json \
  --offline-state-sha256 9c62065602d15be99db84c72f68946f020e2f1315afc446df793a25e2eb4e8b4 \
  --expected-offline-epoch 145 --expected-close-epoch 144 --output var/t546-shop90-catalog-01
```

实际仅root去掉--preflight-only。范围为确定当前目录及真实权威移动，不声称浏览器验收、购买/随机结果/SQL/重连恢复已验。后续root据实际目录选单个普通堆叠商品补固定配置，再做玩家数量入口及经济单证恢复闭环，不扩大区域研究。

验证命令：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_shop90_catalog_current_driver`。15项通过（最终重跑见提交报告），覆盖真实生产75归约/单9B与完整9C、身份与全资产漂移、实际NPC距离、旧UUID/重复目录/禁经济、受限寻路、未知raw不保存、正常和不完整cleanup、145归档和预检无副作用；sh -n通过。未重跑无变化旧全套，未执行任何实服或浏览器。没有必要证据仅留子树var；交可审查提交后停工，里程碑由root核验集成/补丁等价和未保存成果，归档后清临时树/分支；保留活跃/待验/用户/main/主集成，不对外推送、不改main方式。
