# T1139 根包装器有限离线复审

结论：当前冻结版本未发现本范围内剩余阻断。修前自动恢复退出缺口已修复；14 个实际函数、纯内存案例符合预期。未运行 prepare/execute，未调用 HTTP、浏览器、游戏、SQL、服务或进程查询，也未改主库。此结论不是实服验收。

## 具体缺口与修正

穿装 unconfirmed/conflict 会由 PetEquipmentSession 触发自动恢复。原包装器仅跟踪显式 resync；自动恢复后新公开 epoch 与旧 owner context 不同，继承的 close 在 logout 前拒绝，可能留下自有在线会话。实际 Base.close 的两个内存案例保留在 probe-before-01.json：原代次正常 logout；新代次无恢复上下文时零 POST 拒绝。

修正沿已验证 T1084 路径：必须有精确唯一已记录装备 body，才允许 anchor 开启自动恢复清理；实际 auth_progress 验旧连接完整 close、新 manager/zone、固定 arlen1707/map111、新 entry generation。只读等待后 adopt，仅允许正常 cancel/logout，不能重演装备或另发 resync。未派发的 anchor、错误 body、重复派发均不构成清理归属。显式 completed resync 仍由原边界证明并 adopt。

## 修后 14 例

probe_after.py 通过 AST 提取实际当前 build_session、make_session 和 auth_progress，在内存注入状态与元数据，执行实际 state/prewrite/close；没有导入或调用 live main。结果 probe-after-01.json：正常自动恢复后唯一 logout 成功；错误角色、地图、旧 entry、缺原 close、仅 anchor 无派发、错 body、重复派发均零发送拒绝；cleanup 拒绝 resync/equip/move/recall/login；显式完成恢复仍能正常退出。写入、状态读取、等待和元数据 I/O 为内存替身，不代表真实传输时序已经验证。

## 其它已审边界

- 固定 slot0/arlen1707/map111；只有 login/select/cancel/logout、唯一装备和一次 completed resync 白名单；没有移动、setup、采购或其它业务。
- 装备最终 dispatch 核完整当前 selection、固定 bag23/3709 与 pocket5/1318、预览冻结来源、规范 UUID；真实 may-send report 计数不可回退。原 RootOwned guard 的 dispatch/continue 边界保持；提前设置的装备 anchor 必须再见精确请求记录才有作用。
- 初始和恢复身份 adopt 与业务资产核验分开：已取得可信身份后若 flow/current 或资产检查失败，cleanup 仍能使用原身份正常关闭；业务检查不能阻止自有 logout。
- source/lease SHA、角色用途/phase=equipment、PID 与 runtime、UTC600秒 lease、新鲜签发窗口、精确预算及 offline 前态均有本地门。attest 在 prepare/execute 两处调用原 local，再核已知 gateway/SSH 命令特征和恰好四个 127.0.0.1 转发。此轮仅静态阅读，不执行实际系统查询。
- source closure 新增七个显式 browser 依赖，没有通配抓取；结束 SHA 与修后 probe 一致。当前 flow 已集成，来源清单含其实际文件；root 所述338全闭包核验是 root 另行结果，本审查不冒充独立重跑。
- 正常 close 仍核 public epoch 前进、attempt close 完整 roles、offline/零 zone/无 handoff、空 world/latest/pending。资产与恢复 raw 的实际效果须在首次执行后按原包审计；未知资产差异不被 cleanup 当作成功。

## 来源与可复现性说明

最终 wrapper SHA256：`5dedecb07b61d3b0460115513a13a3b6bc8775dea44b1d8e2dc15cc87d2b1fb9`。完整依赖指纹见 source-final.json。

修前缺口先由原源码阅读定位并报告；保存完整 wrapper 时 root 已修成513f8715版，因此 wrapper-fix01.py 明确是第一修正版，不是原稿。原 probe-before-01.json 的 wrapper_before_sha256 标签命名过早，实际指向这个修正版，不能视为原包装器指纹。原文件不改；新增 probe_base_repro.py 更正该标签和路径，probe-base-repro-02.json 复现同一未修改 Base.close 缺口。原失败及修后结果分别保留。

可复现：`python3 /private/tmp/t1139-wrapper-review/probe_base_repro.py`；`python3 /private/tmp/t1139-wrapper-review/probe_after.py`。只读取当前源并 AST 执行限定函数；source-final.json 记录审查时版本。结论限当前冻结源，不授权任何新实服步骤。
