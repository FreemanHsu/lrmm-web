# T063 一次真实满HP自疗 · 2026-12-07
基线c100530；主agent唯一实服执行者，租约已释放。arlen1707离线112/(78,89)，八宠/19背包+11装备，T036/T055基线。只更新自有HTTP80826旧67b4ae0进程，启动新提交，不重启共享ZoneServer。执行tests/browser/test_selfheal_live.py：一次6/lv5自疗给自己，满HP/满MP前置，当前表70MP；不移动/制造伤害/使用道具/管理宠物或装备。正常请求与SSE HP/MP/99记录，不记录私有98/认证。期望单98、同值HP→MP-70→99(1)，同ID不重发、旧epoch拒绝、正常重登资产一致、最终offline。失败留证，绝不盲重发。

PASS：新自有网关84068/c100530；初次epoch1无重试。正常满HP39543/39543与满MP915/915，实际唯一98，依次HP39543同值BD、MP845 BD、matching99 raw_result1，然后confirmed。MP实扣70，无own9A要求。UI选择/取消零请求，同ID查询返回既有confirmed不再发98，旧epoch请求拒绝。正常重登epoch3仍HP39543/MP845、八宠30物品与技能不变，98计数0；最终epoch4/offline/connectedfalse/retry0。主目视真实技能面板结果通过。证据t063-selfheal-live.json与t063-actual-selfheal.png。
本测试没有真实99拒绝、部分确认故障或SQL MP保存读取；不能把当前MP未变化推广为无自然恢复。未制造伤害、操作宠物/装备或消费道具。T064固定6视觉研究、T065 partial探针仅离线开发，实服仍只由主后续独占调度。
