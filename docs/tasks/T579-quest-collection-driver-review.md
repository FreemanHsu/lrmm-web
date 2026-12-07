# T579 有限真实采集driver独立复核

基线root073b520及T578 a9273e5，短期agent仅只读、纯内存Mock，无实服/网络/Chrome/SQL/进程/配置/registry/缓存操作，无文件修改。发现三项，root已交T578精确修正：

1. POST guard使用self.before旧态，fight在此前后规划/截图等等待；当前实体同key换resource/entry_generation或角色降半血，仍可放行攻击。Mock证明continue=True且不读当前state。补临发公开state复核，保持原目标token；这只能缩小窗口，不是服务器永久身份或写锁原子保证，不冒充原子。
2. 唯一显式resync后recover_pending=False；pickup部分结果/超时触发生产自动恢复，epoch/retry+1且last_close精确匹配当前attempt仍被cleanup拒绝，留owned/root_action_required。补仅失败清理的精确last_close/同角色/zone继承核对，不再允许业务/重发，不泛放宽epoch。
3. 20秒战斗上限在click等待HTTP返回后才计时，最多额外15秒；改从调用click或放行7A之前开始，响应等待耗同一预算，超时只自有关闭。

前两项纯内存复现，第三项控制流确认，未实服复现；其它未扩展研究。agent已停工，修正及root验收后追加实际结果，不把审查本身当实服通过。

修正91eff79→b09fb76由root复核：当前state GET重新核同epoch/retry/health/原目标代次资源和drop，MOVE同时重核latest/collision；20秒从click前开始；只在已发pickup、精确旧close/同角色type/map/单zone/epoch+retry继承且新entry ready时允许仅cleanup。未ready或证据不足仍root_action_required，root接管，不猜归属。16项纯测试通过，尚未实服。本次不再扩大研究。
