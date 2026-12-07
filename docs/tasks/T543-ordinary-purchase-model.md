# T543 通用普通购买纯模型、codec 与可信 profile

2026-12-08；共同基线 `10f049d`；独立工作树 `/Users/jun/.codex/worktrees/t543/lrmm-web`，分支 `codex/t543-ordinary-purchase-model`。按 T542 合同实施；只修改本任务分配的两个原模块、一个新 provider、三个测试文件和本记录。未改 session、HTTP、UI、standalone 或总文档。成果待 root 审查集成后验收。

## 实际交付

`OrdinaryPurchase(request_id,pocket,gold,rx_seq,*,profile,quantity,unit_price)` 实现普通单行购买。构造时深拷贝可信 profile 与完整 pocket，二次校验严格整数、正价、u32 乘积、余额、数量上限和所有同 ID 普通零字段。先按0..79寻找能完整容纳 quantity 的同 ID 堆，无合适堆才取首空；满包仍可合堆，不把一行拆到多个槽。预期目标只用于核对，`public().slot` 只有真实目标85观测后才填。

`public()` 为 `kind=shop_purchase`，包含 item/quantity/unit_price/total_price/profile_id、request_id、gold_before/expected_gold_after、inventory_observed/gold_observed/gold_received、slot/status。完整后像与目标85槽同时符合才获背包证据，BE精确减当次total才获金币证据；顺序不限。非目标其它ID duration可自然流逝，其余稳定字段、同ID所有普通字段、新增/删除/移动槽均受核对。前像刷新不计证据，部分后像回退冲突；旧RX忽略，终态先锁存再处理迟到或畸形输入。

`purchase_quote(profile,quantity,unit_price,gold)` 返回 `{item,profile_id,quantity,unit_price,total_price,affordable_max}`；严格校验失败抛 ValueError。affordable_max取可信上限、余额整数除法和u32上限三者最小值。该 helper 不核税率、目录归属或容量，不授权HTTP任意profile；调用方必须从当前tax100目录取得unit_price，锁内重验资格与完整世界。

`buy_request(npc,tax_ratio,catalog_slot,quantity)` 编码单行 `9d npc tax 01 slot quantity:u16LE`；数量1..65535，拒bool、浮点、越界，不含目标袋槽。原 `buy_one_request` 作为 quantity1 包装保持字节兼容。`BuyOne806` 保持旧接口、旧 public 精确形状及旧任意原空槽行为，旧测试期望完全未改；两模型共用金币双证和终态代码。root确认生产新旧HTTP最终都使用严格 `OrdinaryPurchase`，旧类仅留历史测试/探针兼容，不能继续作为新生产目标校验路径。

`ordinary_purchase_profile(item)` 返回深拷贝dict或None；`ordinary_purchase_profiles()` 返回以规范字符串item为key的独立深拷贝映射。只启用806：`profile_id=ordinary-806-v1`、raw_max_count0归一max_count1、`generation=ordinary-zero-v1`、expected_new_fields五零。保留T092实际18配置字段、证据文件SHA256、原Zone版本、T091静态补充字段和T099引用；不从出售provider推购买资格。元数据中的price200只作来源记录，不能替代实时9C。虚构60000 profile仅出现在明确标注的离线测试fixture，807/808/3704/5904/8115均未放行。

## 离线专项与边界

- `python3 -B -m unittest discover -s tests/unit -p 'test_ordinary_purchase.py'`：23项通过（0.007s）。
- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py'`：220项通过（17.522s），含旧27项购买模型、会话/恢复/出售/目录等兼容测试、新provider5项、codec新增2项；无旧期望改写。
- `git diff --check`：通过。

有意义的覆盖包括真正首可容堆（前堆不足且插入顺序不同）、满包合堆与不可拆散、首空、旧806非堆叠、实际目标元数据、完整后像其它资产保护、同ID非零时效拒绝、u16/u32边界与精确最大乘积、bool/浮点/溢出/不足、单证重复/同值BE/回退、两顺序、旧RX和畸形迟到、恢复不可补证、输入/事件/public/provider枚举深拷贝隔离，以及provider当前字段与归档证据摘要一致。

尚未验证新的真实数量成交、普通堆叠生产资格、会话接线、玩家移动和目录入口、真实拒绝/单证断线恢复、刷新与重登、SQL保存；这些由root独占整合验收。本模型只核独占窗口内观测后置条件，不宣称85/BE具有事务ID或持久化ACK。零价、非100税、随机/时效/装备特殊生成、多行部分成交仍未开放。没有网络/API/SQL/凭据/游戏/原目录/公共缓存操作。

全部独有成果在跟踪文件内，无仅存var或临时目录的必要产物。提交后停止写入，不自行清理；本里程碑root核对集成、补丁等价、无活跃使用及未保存成果后，可按持久清理规则移除任务工作树与临时分支。
