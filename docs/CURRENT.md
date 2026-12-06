# 当前持续任务
完整复现1707原客户端在现有测试服上的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，不报百分比。统一入口PROGRESS、FEATURES、CONTRACTS；历史过程见tasks和evidence，不以离线检查替代实服。

## 当前代码与验收
- 主仓库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，无remote/适用AGENTS；旧Documents/lrmm仅研究。本地配置/缓存可用，秘密不输出。
- HEAD dc614a8：真实拆合证据与T116字段研究已提交；e77a08d购买证据、5577962验收脚本；fd1e304为当前加载backend/T112取消修复；114536a：T105–T111数量拆合、写锁guard、69失效屏障、技能zone归属与离线证据。默认571Python+全部JS通过，地图未跳过；T109原25场景/T112原53场景独立复验通过。T111实际离线Chrome11组通过，证据已归档。
- 当前实服新证据：fd1e304网关T114两次首次登录；T099唯一806/100GP购买、正常重登、T098after只读保存均PASS。原8宠/30物品身份不变，新增806槽17。详见t099/t098after/t114证据。
- 新transfer只普通3704拆空槽/兼容合堆，已实现未实服验证；T107仅宠物purecodec，未接生命周期/UI。当前修改仅购买后发现的商店陈旧“只读”文案修正（36JS组通过），不能倒写T099实测指纹。
- 既有实服子范围：登录/移动/战斗/自然物品与核心、3704使用和partial恢复、固定自疗6lv5和partial恢复及原效音、NPC281只读、66/111目录。按各历史源码指纹理解，不冒称本批重新验过全部。

## 活跃任务与文件归属
- root负责公共源/集成/矩阵/证据/提交与全部实服调度。T105–T112均交付且根审，文件归root。
- T113真实正常拆合与新SQL已PASS，T117独立事件/资产/源码复核PASS；文件归root。
- T115购买证据独立复核已PASS并提交，文件归root。
- T116字段研究已交付且root四源/26锚/BC分派复验PASS；T119只pet_view纯模块/unit/task按CONTRACTS实现派生视图，禁止公共接线/实服。
- T118只transfer_recovery探针/unit/task：准备唯一source85-only拆1后断线，禁止实际执行或自动合回。报告中prior_session仅probe证据归档；当前网关重登清空inventory receipt是保留的恢复反馈缺口。
- T120只check_inventory_transfer_save工具/unit/task：准备split32/merged31固定只读SQL核验，基线t113新SQL，严禁实际读取凭据/SQL/实时API。T118报告标准steps资产/gold供T120关联。
- 全部agent无18800/游戏/SQL操作权，不写公共生成缓存；共享目录显式文件独占，root顺序集成。

## 运行与操作权
- 无有效游戏/SQL租约。自有HTTP2490、parent2479 `sh scripts/start.sh`（工具27736仅线索），127.0.0.1:18800，加载fd1e304；最后T099/T098after正常offline epoch9/readyfalse/connectedfalse。旧96304/96298已确认离线并仅停止自有进程、脚本清理隧道。操作前重新核验，不用旧PID猜测。
- 最后真实角色arlen1707：111/(176,116)，金币4172224835，8宠（原6+自然419口袋1:3/1:4），31物品=20袋+11装备。新806slot17×1，serial7716259040861298689；未使用/出售。3704slot18×986，6162slot5×1，107slot6×3，170slot10×1；原宠/重要装备未动。
- T098before/after只读SQL均通过、console已退出；原8pet及30item serial/稳定字段完整，新增普通806零属性/新正serial、恰扣100GP。记录 `docs/evidence/t098-shop-purchase-before.json` / `t098-shop-purchase-after.json`。

## 授权与保留事项
- 用户本聊天明确允许一次普通806/100游戏GP购买，已执行完毕。此前自动审批拒绝发生于启动前，未产生购买；收到明确答复后才重提命令并实际执行。没有现实付款。
- T101第二件806 partial探针仅离线18测试；第二笔没有具体授权，且after工具仅支持首笔。不得自动执行第二笔/盲目重购；部分恢复验收继续保留未完成。
- T102误读旧system.dat曾使账号标识/密码出现在子任务工具输出，未写成果/报告。已向用户披露并禁止重读/复述值；原版研究严格限已知EXE/ASM/SCT。

## 下一步
1. 归档T115独立复核并提交T099/T098/T114证据与文案修正。
2. 根审T113新31item脚本与固定源链接、零消耗18→79拆1→合回及每阶段重登；记录唯一实服操作权，结果不明停止、不补偿重试。完成后只读核槽位/数量/原serial保持。
3. T116明确转换字段后实施宠物生命周期纯状态，并继续原版选择/管理接线；原8宠保护约束不是环境不支持的证据。
4. 第二笔购买恢复如确有必要，先完成可审查准备再提出仅该操作的最小许可；缺授权不阻止上述工作。
原版全功能入口、全地图/特殊机制、成长/其它技能/装备经济/任务活动/多自有账号社交、Windows关键表现对照、长时/多浏览器均保留未完成。整体目标active，任何子任务完成都不是完整客户端完成。

最新HEAD e77a08d已归档单件购买/T115独立复核及文案修正。T113新版31item脚本18纯测试root复跑通过，按T099+T098after精确hash关联核资产；root接管。backend全部源仍匹配加载fd1e304，网页文案为后续实时静态文件。准备唯一游戏租约：111/(176,116)、8pets/31items/4172224835，3704slot18×986->18×985+79×1，正常重登后仅已确认情况合回18×986，再重登/下线/固定只读存档。无其它意图、不使用物品、不再购买。

T113实服拆合PASS：仅两83，拆1后18×985/79×1正常重登，合回后18×986/79空正常重登，共三正常会话、零恢复/页面错误；每步8宠/原31items完整保护/金币4172224835不变，最后offline。游戏租约释放；root现持唯一只读SQL租约核最终serial/槽/数量（仍31item配置），不发新游戏请求。

T113新SQLfinal PASS且console退出，租约释放：与购买后SQL全部31item serial/稳定字段、8pet serial/位置、金币相同（仅自然duration不强求相等）。HTTP2490最后offline epoch15；普通3704仍986，806仍slot17×1。root查看真实split-confirmed及merge-relogin截图，T117独立证据审查进行。新证据t113-inventory-transfer-live/与t113-inventory-transfer-save.json，未将旧SQL当新验收。

T117最终独立审查PASS，17完整快照、真实双槽事件及全部31item/8petserial复算一致。正常拆合子范围可验收，partial/服务端真实拒绝/其它物品/原Windows仍未验；当前无游戏或SQL租约，全部agent离线。下一步T118探针根审及T119纯视图整合。

T118 root8离线tests通过，主审epoch/world误abort缺口已修并复验；还未运行。T119 root17新tests及12历史67向量复验通过，纯模块未接线。T120保存工具纯测试进行；T121新短期agent仅单次网页merge脚本/unit/task，必须先有T118真实partial与T120 splitSQL且root另审另发命令，绝不由T118自动调用。最终合回脚本准备完再调度partial，避免未知状态自动补偿。所有agent仍无真实操作权。

HEAD1566c5d已提交T118准备探针及T119纯视图；root读完整T120固定只读工具并复跑21unit通过，接口交付归root。T121单独显式合回脚本仍在准备，故尚未执行partial、不改变当前31item布局。
