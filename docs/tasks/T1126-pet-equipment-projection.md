# T1126 · 口袋宠物装备与统计权威投影

root公共代码任务，基线b9dff722，依赖T1120原证与已集成T1124 codec。当前只接纯PetView/PetLifecycle及既有OwnerPetSession适配验证，不开放4F/API/UI或新的实服权限；网关仍加载9f74c741，磁盘投影改动尚未加载。

## 有效投影接口

PetView新增`equipped(slot,item,duration)`（仅口袋、非零item）、`removed_equipment(slot)`（活动/口袋）、`updated_equipment_duration(slot,duration)`（既有非空装备）及`updated_pocket_stats(stats,synergy)`（仅口袋BC）。全部真整数、开放capacity0..3、三装备数组和完整字段检查；返回新不可变投影，origin完整120B/hash永不改写，generation不变，仅revision递增。装备结果允许权威替换已有槽；可操作入口的首空槽准入应由意图/会话独立检查，不能用它过滤服务器实际结果。

4E派生item/duration、stats_current=false；4C根据原客户端402ce1..402d24清item和duration，保留已有stats_current，不推断背包返还；3D只改实际duration且保持原stats_current，不制造经过时间或属性。只有真实BC actor10..29的14项stats及synergy恢复stats_current=true，HP/maxHP派生自已接收stats，任何生命变化都保留，不统称自然回复/持久性修复。4E item0、闭槽/未知目标、空装备3D保守拒绝并保持原状态，不猜新身份。

PetLifecycle仅新增T1124四opcode及口袋BC分派。4B是数值notice，不能直接当某请求拒绝/成功；与既有90一样推进本地序号而不改records。4C/3D目前只归属当前records；新的事件尚无retired来源原证，因此不复制旧active BC/BD的retired归属例外。旧epoch/不递增sequence先隔离，所有解析/派生完成后才原子提交。旧active updated_stats/updated_stat的storage限制保持，未知对象或畸形包不创建新宠、不回填ACK。

既有OwnerPetSession通过真实候选生命周期投影事件；口袋装备不改变active成员latest/运动或pet_snapshot收到的67源。完整入图屏障与owner context失效守卫保持。未来Standalone接线需先正常投影，再向意图提供准确before/after/sequence/time；本task不在边界未冻结时私自开业务。

## 验证与原失败

新增test_pet_equipment_projection使用T1114 actual03/785 pocket0真实原record（SHA602212afb7df11bfebd9b1c1e3ff662d2a62c28bca9ed8c4a27262e5a535f10b）；所有4E/3D/4C/BC交易事件均明确synthetic，不称实服穿装。最终11项涵盖完整来源/代次保持、三阶段统计、timer不补统计、移除不造物品、新67新origin、原子拒绝/旧代隔离、未知4B notice、active与retired边界、既有OwnerPetSession和完整入图/失效context。

初次projection01八failure两error为测试常量抄录多出2B（122而非120），原SHA/长度检查立即发现；原稿和失败日志保留var/t1126-projection-test-draft01.py / t1126-projection01.log。从固定原报告精确替换常量后projection02十项通过，未修改产品以接受错误原包。相关原PetView20/Lifecycle21/OwnerPetSession28与复活组375通过（日志末launch_chrome失败JSON属于既有mock cleanup测试，不是实际Chrome失败）。T1127独审发现被动到期路径先BC再4C且无后续BC；root修4C只保留统计当前性（false仍false），新增缺BC与真实顺序形状探针后11项通过。T1127正常OwnerPetSession独立探针通过、无剩余阻塞。原发现依据静态diff与原二进制窗口，没有修前完整文件或失败探针，不伪称保留了不存在的失败。公共代码尚未加载或开放业务。
