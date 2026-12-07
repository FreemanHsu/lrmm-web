# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。总目标未完成，不报整体百分比。范围FEATURES，公共接口/授权CONTRACTS，历史PROGRESS；本次前完整状态见tasks/T369-374-current-history.md及其前序历史索引。

## 仓库、运行与操作权

- 主库/唯一集成位置 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main仍保留143063a，无remote/适用AGENTS。当前提交以Git为准，最近6c3f6b7接受保存与出售契约、d0be34c出售纯模型、1654516 SQL工具、75fa55e重登差异、01869d8重登工具、d4b3b9f旧提示修复、529347e在线静默修复。
- 自有网关**PID72437/父72427/session19552**，cwd主库，仅回环http://127.0.0.1:18800，**实际loaded c5500996fa3e8d2dbda6eb8b9df4f61cd5fe55ad（73 Python文件）**。root已对每文件与commit逐字核对，证明evidence/t380-loaded-runtime.json。原55097/55091在fresh offline44/close43完整复核后已退出，旧session60411 exit143、五端口释放后才新启动。
- 最新fresh运行实况：**offline44/retry0/world=null/connected=false/ready=false，last_close=null，zone_connections0，sale session/operation/history全空**。不是旧close43；新的游戏操作仍须fresh GET。当前尚未出售任何物品。
- root唯一游戏/SQL/console/进程/cache操作权；目前无在线角色，子agent仅离线。普通运行`LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`，配置与缓存可用，无Windows运行依赖，不停止未知进程或抢占端口。出售生产接线已运行，待T379冻结工具后root单次实服。

## 最新角色资产与保存

专用uid1/角色slot1/type0/name1707120701，hero serial7716319698333339649；最后真实入图epoch43为057/(107,108)、level1、HP16/16、GP0、称号1、无出战宠、装备空。

- 12背包：0=8326×1(duration10800)，1=8593×99，**2=8115×9**，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。尚未出售任何物品。
- 六宠全部口袋/装备槽0：**槽0=208 lv16 variant0 HP121/121 MP35/35**（T354复活、T359从出战0收回服务器首空0）；2=208 lv16 variant1 HP126，3=208 lv16 variant1 HP136，4=327 lv38 variant1 HP717，5=278 lv35 variant1 HP514，19=341 lv38 variant1 HP689。其余T304交换布局保持。
- **T370实际固定九SELECT保存核对通过**：目标SQL serial7716366045677772802已hench_order0/state0/HP121/MP35，8115槽2×9，其他已选字段与预期一致，零differences。348源/20离线采样/正常console退出已root核，evidence/t370-pet-management-save-01.json SHA945c67633c55c0c2dfed9f8001a8d76904064d981a1a17f73e87e1fa8479508e。仅selected fields；未证明last_check_time等未选列、原子保存队列或崩溃耐久。
- T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f / SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43不变，不重复领取。旧806购买授权已执行，不重复使用。
- arlen1707未动：历史T175为111/(176,116)、GP4172224835、8宠31物品；806槽17未使用，3704槽18×986，6162槽5×1，107槽6×3，170槽10×1。旧SQL T128不冒充本轮新实测。

## 已验子范围及保留失败

- T354唯一C3/A4/85 confirmed，卷轴10→9；整工具因未点正常同步及旧cleanup64KiB界限failed，T360续验epoch守卫拒绝零POST，T361恢复资产核对后正常退出。原报告全部保留，未重复消费。T363已修合法config至4MiB。
- **T359真实正常召唤/收回通过**：工具82ca3d8/loaded529347e，8D→8F+BC，再8C→53/8E/67首空0；取消零POST、reload后正常同步、105.029秒零Zone接收/3空心跳、同epoch41/retry0、资产不变、正常offline42。root295源/58响应/6图主验，evidence/t359-pet-management-live-01/report.json SHA480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0。T368已修确认后旧选择提示，7专项/16收回/15口袋JS通过并登记默认脚本，未重做资产操作换截图。
- **T369原重登报告仍failed**，SHA81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b。实际ready完整前像仅槽0 wire96..99由20912e00变00000000，其余716B与全部解析资产不变，正常cleanup offline44；后续面板截图/正常工具结束路径未执行。T373证明wire96来自局部封包对象而非真实H+58，Windows不消费为功能状态；root核4原源/5完整窗/12锚。仅接受固定失败报告的功能资产重入子范围，不宣称全720B一致，不推SQL计时归零，不为passed重登。T370只对该固定两SHA/固定4B差异建立证据桥。
- T364静默误断修复：69成功后首字节可等待，帧开始后有90秒期限，心跳30秒/发送3秒并监督失败；20新传输/54既有client、默认2984 Python/90.065秒及全部JS通过、无资源跳过，T367独审。首遍全量与T366编辑重叠的2个mock失败保留，稳定第二遍通过。此后新工具/提示/纯模型有各自相关回归，未把旧完整套件当新全量。
- 原T330正常移动/受阻/恢复、T334正常面板/画布/390px等可靠证据复用，不重复区域研究。NPC正价9F仍未实收，完整复现的其他缺口保持矩阵。

## 当前出售批次与文件归属

**T380集成进行中**：T375已65ad75a→6833f3b、T376已ce2e049→15af005，两个原agent停止写入；root生产接线已提交c550099并加载。24项sale session已改走生产dispatcher通过，24组JS通过；默认3079Python通过；JS首遍旧scroll夹具缺sale组件失败，修为真实组件后完整默认JS重跑通过，var/t380-sale-integration-js-02.log。T382实际Chrome8组通过，root核60源码/5图；其中两源码在结束后仅修出售忙锁提示，精确差异已记evidence/t382-sale-browser-02/README.md。T379仅tools/check_shop_sale_live.py、专属unit/doc；T381只读审查/专属doc；T382仅tests/browser/test_shop_sale_offline.py、专属doc与var/t382-*，三者均离线无实服权。T381/T382已停写主验；新增T383仅tools/check_shop_sale_save.py、可选model、专属unit/doc准备九SELECT保存核对，无实服权。详情tasks/T380-sale-production-integration.md。

1. **T375 / t375_sale_ui**：worktree `/Users/jun/.codex/worktrees/t375-sale-ui/lrmm-web`，branch codex/t375-sale-ui，base6c3f6b7，独占新web/shop-sale-ui.js、自己的JS测试/任务文档。正常NPC→出售→单件预览/取消/确认、未知只读同步与历史隔离；root负责index/dispatcher/shared busy/单向paint接线。
2. **T376 / t376_sale_session**：worktree `/Users/jun/.codex/worktrees/t376-sale-session/lrmm-web`，branch codex/t376-sale-session，同base6c3f6b7，独占新gateway/shop_sale_session.py、自己的unit/doc。按CONTRACTS继承ShopPurchaseSession，独立mode1服务与SaleIntent、实际write guard/完整资产连续、超时未知不重发；已知完整旧9C后可以关闭并正常重开，未决关闭仍锁，不能加非原版“一NPC每entry只能开一次”规则。
3. **T378已root实际主验**：固定只读查询正常退出，三次offline44不变。NPC90=057/(100,104)/type2/sell_type2/ratio50；5904–5907price550、5908–5910price825，其余普通profile符合T372/T377。evidence/t378-npc-sale-configuration-01.json SHAba0e38436b1e736b7d04a4aa760a158b2633b477f6a377c9cc59b15563ba15d8。root新增shop_sale_price.profile及3测试通过，尚未接入运行网关，不是实际成交。
4. root：主审/公共契约/集成/价格provider/唯一实服；T374纯模型已37ec7df→d0be34c主验22tests。provider默认None不得卖，当前配置核验+真实9C后才启用；预计普通5904候选275GP但尚无真实成交。全部虚拟资产已授权，无需再次询问出售许可。UI/provider状态不能成为假成功。

T372/T377原证据已主验：9B npc01→5B9C type/ratio，单件6B9E→85mode0→BE，GPcap4200000000；5904..5910非堆叠count1、附加全0、base550/825、原SCT列19=0不触发值2禁售、restrict列20=2的bit0未设。真实配置已T378核，仍须当次9C；收入由后端可信profile+当前9C给UI，不用购买tax/count解析卖回复。现完整出售功能仍未交付。

T347已实际只读配置：057/111 mob_able0，112/130为1，<=3级8个候选都在130（resource1/2/3/4/5/204/205/206、基础级1）。T371未发现已证057→130正常回路，保留缺口、不判本环境不可用；不重复SQL确认旧gate或扩大地图调查，优先NPC出售正常经济闭环。原057→111→112路线可用但112战斗安全未证。

## 里程碑清理与授权

T358已清理31旧任务worktree/分支/附件；337文件/297620254字节与Git bundle先归档忽略目录var/milestone-archives/t353，公开evidence/t358-milestone-cleanup。T374本次已确认停止、22tests主验、三文件与集成commit完全一致/patch-id等价、tracked/untracked/ignored均空且无var产物后清理其tree/branch/附件，evidence/t374-worktree-cleanup.json。现保留main/主集成分支及上述两活跃worktree；每里程碑依CONTRACTS再清理，不等项目结束。

用户已明确允许测试服任意虚拟资产使用，无需逐次审批；仍不得现实付费、删除重置角色存档、DB/规则概率/GM写入、共享中断、无关玩家交互或对外发布。凭据仅既有helper内存/输入流，不进stdout/argv/报告/截图。不修改旧目录，不重跑已完成操作凑证据。
