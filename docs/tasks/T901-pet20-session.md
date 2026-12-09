# T901 · 首个自有宠技20独立会话

基线为root发布本任务提交，已有T900纯模型82890b70、T894原证和T899当前配置。目标是可接入正常客户端的独立session，不重复技能研究。必读gateway/pet_target_skill.py、skill_cast.py、return_scroll_session.py、owner_pet_session.py、pet_heal_session.py、fireball_session.py、CONTRACTS顶端T899、research/t894-pet-skill-entry.md。仅新gateway/pet_target_session.py、新tests/unit/test_pet_target_session.py和本记录；root独占client/standalone/公共UI/总记录。禁止网络/Chrome/API/SQL/凭据/生成缓存/外部进程；不复制登录/转图。

冻结接口见CONTRACTS顶部T899。实现独立PetTargetSession，无继承其它session，不侵占主人skill_intent/CD；复用request_lock、严格现pet投影、sharedgate、client新guarded方法。测试用真实Connection/写锁harness，参考return-scroll独立会话测试，不要求本树配置/缓存。必要覆盖唯一写/RX floor/写锁前源变/主人CD独立/每宠CD与换宠代际/99+该宠MP两序/自然回复/拒绝0/14/超时/新login不补ACK/自动战斗与代际失效，不造假HPMP。

交付提交、具体测试与host钩子说明；无外部实测，不标功能验收。必要变更公共契约先向root说明，不改公共文件。任务停止后由root集成验收。

## 离线交付

新增独立 `PetTargetSession`，不继承其它技能会话、不设置主人 `skill_intent` 或 `skill_cooldown_until`。保留独立请求/收据、每entry+slot+宠generation冷却；预留与实际Connection写锁两次完整核对，写锁内重建纯模型并冻结真实当前MP、RX floor和float monotonic时间。排队期间正常宠物HP/MP恢复不会因roster revision变化被误拒绝。仅已接受的OwnerPet BC/BD，且before重放等于当前after、after.last_sequence等于当前RX时，才可提供该宠MP证据；99沿严格五字段解析，不读尾value，不写任何HP/MP。

root追加的两个有限hook已实现：`pet_target_attack(slot)` 在普通宠物攻击实际发送成功后按当前entry/slot/generation记战斗经历；`pet_target_combat(source=None)` 在严格解析7B/7C后、普通战斗归约前调用，source为当前主人宠时也记经历。经历使该代宠物不再出现在capabilities，普通stop不能释放；新entry或宠换代后释放。任何pending期间combat均保守unconfirmed，不把自动99和MP扣除拼作手动ACK。无关玩家战斗在idle时不锁全体宠。

必要host钩子：构造器一次init；顶层capabilities/operation快照；公共技能/商店/旁路共享check_pet_target_idle；phase、新66完成ownerreset后的entry、完整69后的ready；严格OwnerPet已接受后的owner观察；99观察；所有包归约末continuity；上述combat/attack钩子；正常API调用cast。client调用固定 `send_pet_target_guarded(slot, monster_id, guard)`，由root实现。恢复只abort本次仍拥有的transport并沿正常reconnect，不重发、不补旧ACK；终态收据不因迟到发送异常降级。

验证命令：`/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_pet_target*.py'`。包含T900纯模型18项及本session20项；session使用真实GameClient私有guarded发送、Connection写锁、OwnerPetSession与PetLifecycle，所有包为明确合成。公共新client方法尚未合入本树时测试仅用同一生产私有发送wrapper；root集成后自动优先走公共方法。覆盖唯一写/幂等/写锁前身份与位置变化、源MP自然回复、RX floor、两证两序及完整BC、0/14/已扣MP拒绝、主人CD独立、每宠CD/换代、战斗经历、超时/取消/挂drain、终态锁存及新login不补确认。无配置或缓存依赖。

未验：正常网页接线、真实手动施放、服务端随机结果与真实拒绝、真实断线/收回/重登资产核对均由root安排；其它宠技/等级、自动战斗并发归属、音画和效果收益不在本交付。没有网络、Chrome、API、SQL、凭据或外部服务操作，没有独有var产物。仅本任务三个允许文件；无需归档未跟踪运行产物即可按里程碑清理。
