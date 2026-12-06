# T127 数量转移恢复历史网关接线
主agent实现，基线3324f24；与T124 UI同契约，当前未实服验证。

新增InventoryHistory mixin：submit时保存本次transfer对象、原epoch和已选角色name/slot的私有所属；finish未确认/冲突时仅记一条深拷贝，不混入当前意图/cache。新66同所属且新epoch恢复只读world.inventory_previous，自动重试仍保留；不同/未知所属丢弃。原操作后来的全量/增量不能改旧终态。手动login起点/logout清除内存历史。

begin_transition在清掉旧world/epoch前先将pending库存意图锁存unconfirmed，避免丢失跨图未知结果。新明确意图不受历史阻塞，确认属于新意图。历史不是数据库保存/永久账本，也尚不扩展move/use/core的历史UI。

7个新离线网关集成测试通过：源单85后恢复、conflict/deepcopy、已confirmed不归档、切图前锁存、错误/未知所属、显式退出/新登录清除、新意图不阻塞。最初test缺少地图字段导致KeyError，补齐fixture真实上下文后通过；不是修改生产预期。默认回归运行通过（681Python+当时全部JS），T125正在增加独立pet测试，最终合并回归另记。

T128准备可选只读浏览器helper，T118脚本在真实自动恢复后通过生产refresh读取当前状态与显示历史；尚未执行。旧T118证据属于改动前，不能称新UI实测。
