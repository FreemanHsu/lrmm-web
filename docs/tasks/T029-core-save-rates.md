# T029 核心保存与自然掉落验证准备
基线681af67；只读静态研究，文件独占只可新增docs/research/core-save-and-rates.md、tools/research_core_save.py、docs/tasks/T029-core-save-delivery.md。
必读docs/research/core-pickup.md/core-entry-barrier.md、tools/check_inventory_save.py、docs/research中的数据库/成长/宠物相关证据、原资料中的服务端SQL/配置。禁止实服/控制台/SSH/登录/DB连接/修改/进程/缓存/公共文件。
目标A：找gamedata宠物持久表/owner/storage/slot/resource/name等实际列与存档路径、u_hench类表真实schema依据，拟定最小只读SQL来核对当前自有id_idx1 hero_order0既有六宠及未来新增核心。绝不能猜表结构或打印凭据；原DOC凭据不可输出。
目标B：静态调查112当前已见怪物372/373/374/419及地图启用/核心概率配置；把本地版本/实际部署未核验区分。给最小SELECT用于未来主agent读取现服启用概率，不改概率不保证掉落。识别条件（角色200级/怪物等级/贡献/倍率）可能导致0的真实依据。
输入输出：报告源路径/SHA/函数或表行证据；工具可默认archive-only验证永久内嵌非秘密有限锚点，不能仅引用/tmp；有条件full-source明确区分。禁止在此纯研究耗无界时间；最有用的具体SELECT和schema证据优先，缺证据明确写未知。
交付只待验收，不声明新随机结果或SQL实测。
