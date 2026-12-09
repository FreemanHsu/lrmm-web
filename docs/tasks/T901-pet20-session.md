# T901 · 首个自有宠技20独立会话

基线为root发布本任务提交，已有T900纯模型82890b70、T894原证和T899当前配置。目标是可接入正常客户端的独立session，不重复技能研究。必读gateway/pet_target_skill.py、skill_cast.py、return_scroll_session.py、owner_pet_session.py、pet_heal_session.py、fireball_session.py、CONTRACTS顶端T899、research/t894-pet-skill-entry.md。仅新gateway/pet_target_session.py、新tests/unit/test_pet_target_session.py和本记录；root独占client/standalone/公共UI/总记录。禁止网络/Chrome/API/SQL/凭据/生成缓存/外部进程；不复制登录/转图。

冻结接口见CONTRACTS顶部T899。实现独立PetTargetSession，无继承其它session，不侵占主人skill_intent/CD；复用request_lock、严格现pet投影、sharedgate、client新guarded方法。测试用真实Connection/写锁harness，参考return-scroll独立会话测试，不要求本树配置/缓存。必要覆盖唯一写/RX floor/写锁前源变/主人CD独立/每宠CD与换宠代际/99+该宠MP两序/自然回复/拒绝0/14/超时/新login不补ACK/自动战斗与代际失效，不造假HPMP。

交付提交、具体测试与host钩子说明；无外部实测，不标功能验收。必要变更公共契约先向root说明，不改公共文件。任务停止后由root集成验收。
