# T713 · 当前治愈目标配置与私有sender

root基线ba9962a；复用T709有限原两端契约及owned_console_query既有有界SSH控制台通道。唯一固定只读join SELECT核skill6/lv5及property，19个数字实际等于`[6,5,70,8,0,70,0,4000,6,0,1,0,10,8,1,8,1,1,1]`，恰好一行、两个唯一性count1、target/pk mask长度8且binary等于t1111110。console_logged_out true，source hashes stable，lease var/t713-pet-heal-config-lease-01 released；无游戏登录、数据库写入或当前角色操作。

报告docs/evidence/t713-pet-heal-config-01.json，SHA712428bf42dd6bffe4d6286dd67b9e9889eb277ab16e9ea7b1d44957f7d5fada。gateway/pet_heal_profiles.py返回约定的脱离副本6字段，明确不是运行内存、全宠许可或施放证明。独立profile检查固定原19数与报告哈希，不仅检查工具自报complete；query classifier额外拒绝空/重行、每列-1及bool，共40反例。

GameClient新增send_pet_heal_guarded(owner_entity,slot,guard)，复用同一私有5B、同一zone身份捕获和真实Connection写锁，不接HTTP私有字段、不输出98。3新client专项+7既有同族+15旧selfheal和1profile检查通过。首轮新fixture把heals()（记录尝试、在真实锁前）误当已发帧，实际writer帧未变；修正为等待heal_started、核一次尝试且零新增writer帧，未改生产sender也未放松写前guard。

T712负责共享技能会话，T714负责正常目标UI，root接API/钩子后才开放可操作功能；本提交仍不是实际宠物治疗。目标资源0x80禁止位、实际地图射线/距离/拒绝及成功/恢复样本保留验收欠项。默认5725基线ba9962a在这些新client/provider改动之前，不能把其default结果挪到新代码。
