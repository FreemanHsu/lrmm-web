# T025 宠物完整记录与入图快照屏障
基线1a3c727。必读docs/CONTRACTS.md、docs/research/core-entry-barrier.md、docs/research/core-pickup.md、gateway/entry.py、standalone.py（只读）、tests/unit现有入图测试。
直接共享checkout，严格文件归属，无同文件并改。
独占改gateway/entry.py；可新建gateway/pet_snapshot.py、tests/unit/test_pet_snapshot.py、docs/tasks/T025-pet-entry-delivery.md。其它文件需先告知，不改standalone/公共docs/现有测试。
目标1 pet_entry验证storage0 slot0..2或storage1 slot0..19（其它拒绝），保留当前字段并新增record_hex完整120字节十六进制、raw_hash SHA256、variant=record[30]（如研究只证偏移不证语义就只保留raw，不猜）。
目标2纯PetSnapshot类（无网络/文件/world写入），__init__新屏障；observe(pet)在complete之前检测同storage:slot重复：相同record接受、不同record ValueError。finish()只在外层成功解析68之后调用，complete True（零pet合法），返回None；完整之后observe不把合法后续宠物更新判为初始重复；records只需保留初始比较数据；public不必要。不替代全局REQUIRED/active-pet入图就绪。
外层主agent负责：新66实例化，成功67 parse再observe，成功68解析后finish+world.pets_snapshot_complete；disconnect/transition/logout清空/false，epoch/client guard沿已有结构。不得提前69。
测试依据静态锚点+已有fixture；零宠/稀疏槽/全23槽/重复/非法字段/原始unknown字段完整保留、mutableHP导致hash变化。不得假称实服验证。
无登录、实服、控制台、进程、缓存操作；不提交共享checkout。交付有限实现和测试结果，主agent验收。
