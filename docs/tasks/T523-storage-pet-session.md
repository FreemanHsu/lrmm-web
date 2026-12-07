# T523 宠物仓库存取会话

2026-12-08，基线 af17766，独立 `codex/t523-storage-pet-session`。只新增 `gateway/storage_pet_session.py`、`tests/unit/test_storage_pet_session.py` 和本文。按 T519/T522/T523 冻结接口实施，未修改公共 owner/StorageState/Standalone/API/UI 文件。交付后停止，待 root 集成验收。

## 已实现

无父类协作 `StoragePetSession` 排 Gold/Purchase/Item/Storage 前。严格八字段 `transfer_storage_pet`，deposit 源为 `{record_hex,generation,projection_revision}`，withdraw 源为 `{record_hex,raw_hash}`。可信 provider 默认 None；root 返回严格三字段 duration_type/duration/restrict_type，前两者均0，独立校验存入 restrict bit8，取回不增加该存入门禁。允许 variant1；纯模型坚持无装备与整只转移。

唯一请求、request_lock、最多256条精确语义缓存，返回独立深副本，不重发。初始完整66/68/技能/宠物快照及完整任务快照、当前角色健康、当前NPC/位置与共享门禁均校验；真正 GameClient 写锁 guard 重验来源、完整目录/详情、provider、背包装备/GP/skills/SP/quests/地图及所有宠物归属，写入时冻结接收屏障。存入来源需要仍与原始67一致，不能用派生复活/召回视图的旧原文冒充当前源记录。

F8 经过真实 StorageSession/StorageState 归约后观察。仅精确 `pet_update`/`pet_remove` 的 complete=false、同catalog、revision+1、对应原因与两详情清空是预期失效；不会凭 F80701 内嵌口袋地址记录构造仓库目录。67/91 hook要求当前实际owner对象、接收序号和 before/after 对应，调用纯 PetLifecycle 一次无副作用重演核对实际结果；完整 pocket 原文和版本冻结，active沿稳定归属投影允许天然HP/MP变化。实际目标原文由 StoragePetTransfer 严格核对，92..99没有例外。

`storage_pet_operation_view` / `storage_pet_operations_view` 与 SSE `storage_pet_operation` 保留原模型public和所有冻结会话身份。双证 confirmed、唯一原拒绝2..6且无单证时 rejected；确定资产/目录矛盾 conflict；静默、未写入、缺证、超时、断线和替换68 unconfirmed，不退款、不造ACK。关闭不释放未决锁，可保守恢复。同角色重新入图只保留最后 prior_session，当前列表清空；不同角色不继承；明确 logout 需要宿主显式调用 `clear_storage_pet_history()` 清宠物历史。旧读timer/旧宠物token不能结束新意图；无pet时必须直接delegate super，原金币/扩容timeout及68恢复不受阻。

## 验证

全部是离线合成传输与临时runtime；无网络、API实服调用、SQL、真实registry、共享cache、游戏进程或旧项目写入。

- `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_*session.py'`：101通过，其中T523新增23专项。
- `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_storage_pet test_storage_pet_detail test_owner_pet_session`：50通过。
- `git diff --check`：通过；仅约定三个新文件。

新增专项覆盖两方向真实F8/67/91归约、外层库0/内口袋5、完整目录不造状态、variant1、两域缺证/拒绝/字节漂移、来源版本/装备/provider、完整非目标资产、自然active HP/MP、真正写锁屏障、错误/取消/超时/同步成功后迟异常、旧读和旧pet计时器、共享锁、关闭、NPC变化、上下文更换、256缓存、同角色prior与logout。

Standalone组合测试使用实际生产packet及owner归约，测试子类仅补root指定owner/per-packet/full68 hook；当前不是“生产已接入”的声明。root随后把同mixin加入Standalone后，测试直接使用生产StandaloneBridge，不再覆写owner或on_packet；旧基线才使用显式shim。68测试在真实库存归约后同包恢复，未依赖归约前顺序。另验证生产共享gate和实际85非目标资产变更导致conflict。

## 尚未验收与有限支持

root仍负责生产接口/路由/快照/owner hook/每包continuity/68恢复/provider、正常网页与唯一实服。未执行真实宠物存取、真实单证中断、正常重登、保存/SQL或原版视觉验收；不把模块提交宣称完整仓库功能完成。

严格首域需要当前口袋地址原文；deposit不支持已有A4/召回派生但尚无新完整67的来源，其他口袋宠只有异地址origin时也保守要求新完整记录。真实时效字段差异必须root按T519单独有界裁决，不泛化忽略；装备/其它配置类型仍未开放。操作成功后目录保持失效，需玩家明确08及必要03才能进行下一经济操作。

本树/分支仍待root验收集成，不能提前清理。无独有var产物，测试临时目录自动删除；里程碑后root依统一规则核验停止/集成、归档必要材料再清理本任务树和临时分支，不推送或改写历史。

## Root复审修正：宿主登出显式清理

Root发现生产 `StandaloneBridge` 自己定义 `logout`，加入基类的mixin同名覆写会被遮蔽；首版测试额外派生组合把mixin放在Standalone前，掩盖了这处真实MRO边界。已删除mixin异步logout，改为同步 `clear_storage_pet_history()`；root须在真实 `StandaloneBridge.logout` 成功路径内、仍持有request_lock、完成set_phase/offline之后调用。旧选角校验异常不能调用；断线重连也不能调用。

新增窄验证直接使用实际Standalone.logout的method resolution：禁用显式helper时真实logout仅隐藏旧收据，内部历史仍在；显式helper才清缓存、最后收据、角色归属及pending。另用真实旧selection_guard异常验证当前pending对象、历史、角色/world/client/epoch完全保留且helper未调用。测试没有新增logout shim，也不把测试中的显式helper调用冒充生产接线；公共Standalone仍由root独占。

后续验证：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_storage_pet_session` 24专项通过；不重跑未受影响的纯模型、旧仓库大套或实服。上述151项为首交付时已通过记录。
