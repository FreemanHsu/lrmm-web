# T1630：出城、召唤和单次攻击发送的真实有限结果

原报告仍是 failed。接受真实914新66位置152,95/HP73/MP15及完整912前像、4次正常移动含B0到915/003(23,178)、当前口袋1/208召唤confirmed、唯一普通攻击HTTP200/sent/7A及正常退出916。没有命中、XP、奖励、收回或本次新保存验收。

915目标为当次4:32/resource2/entry_generation2，原HP17未死亡；208仍活动0/generation7、HP182/MP58/XP73469。主人HP73/MP15、XP65639/SP3/GP7978624及五口袋/18库存/全技能/44/任务等保持。原760417b21dabd9ea891f由生产decode_update解析为motion slot1、budget4，C23,178→T29,171，position_valid=false，未证明服务端到达。主人保存位置不能取此宠物target。

原验证器将76的packed byte1误当slot，第一poll误拒后正常关闭自有连接，没有重试或召回。T1631仅改成生产decode_update，保留完整长度/当前slot限制及原MotionLedger代次/路径证明；47个有限检查覆盖budget0..31、异槽、坏长等。T1625原合成输入固定byte1=1，即slot1/budget1，恰好没触发错误；这是验证覆盖盲点，原fixture/失败和解释保留。

root与T1632均用实际fresh→summon arm/dispatch→真实HTTP登记→confirmed→attack arm/dispatch→真实HTTP登记→poll/末candidate，调用修后GrowthAssets与真实MotionLedger组合重放通过。状态仍pending_target、settlement_complete=false；不能把修后回放称新现场成功。root首轮审计错误选了稍晚entered_003快照比较保存route proof；改回实际normal_move_057_4完整边界后通过，原审计失败保留。

620执行源tar逐成员SHA核同；81原捕获行，末完整candidate后仅远端4:22的一条78，不更改自有资产，不称尾后完整world。65×1/CE×2有计数无payload，未称全部RX捕获。25.80秒、9POST全200，正常offline916、完整close914/login+manager+zone。根fresh核来源/代码/缓存/HTTP/无使用者后released；active租约仅保留冻结原授权。

下一次先核新的66/67、完整资产、生命/XP及平静会话。208已经在活动槽，禁止重新召唤、同entry继续或盲重发旧目标。若新fresh成立，使用当时新实体及原普通操作继续；旧回退/保存/原表现/长期运行欠项仍保留，总目标未完成。
