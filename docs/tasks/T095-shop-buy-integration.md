# T095 · 单件购买公共网关整合
基线dc79bc5，root拥有gateway/shop_purchase_session.py及standalone/shop_session/skill_session公共接线、HTTP/根UI/DOM/回归。T093独占纯BuyOne806模块+测试；T094独占ShopUI+测试；所有子agent无网络/SQL/游戏权限。当前HTTP93333仍5eb8c1f目录只读版、offline epoch6；尚无购买实服/9D。待pure模块交付后接线和全回归，不因研究和目录成功称成交。
独立shop_purchase_intent/requests/context(严格epoch/client/world/zone/catalog_flow)与world.shop_operation，256ID exactintent防重、3秒send/另3秒wait；新66保留旧终态prior_session但重建请求表。公开pending局部证据用于反馈，只有85新空槽806×1+BE-100才confirmed；同值BE不判拒绝，未知/partial/取消发送/超时只关闭自己的zone并重新取全量，不重发、不倒填、不回滚权威世界。
目录与买入状态分离；选择/取消在本地，close目录不撤销已发9D。52/6D/NPC复用使本次未决买入unknown恢复；关闭本地目录本身不作失败ACK。所有原check_shop_idle加购买门禁，读目录/移动/战斗/技能/普通拾取/核心/背包/NPC/resync不能与未决购买交错。成功发送返回或异常前如果双证已确认，不能降级。旧context任何返回/超时/取消不能关闭新zone或返回新请求结果。
固定当前已审范围：resource66/map111，目录kind2 item806/base100/tax100/quantity1/费用100GP（T090真实目录与T092当前SQL）；来源字段均由HTTP expected与目录revision/slot/现可见NPC核对。alive、完整68/Pet/Skill快照、无动作/资产pending、权威16格范围、MP无要求；不使用染色药、不自动购买第二件、原8宠/30物品保护。新serial只读SQL应在真实成交及正常重登后验证，当前未做。

主验追加：首次默认469Python与全部JS通过，无地图跳过；之后新增逐一epoch/client/world/zone/flow的成功/错误/取消返回、计时器与观察器隔离，共16购买整合测试通过。T096发现UI关闭与购买拒绝交错卡锁，T094修复、36组Node通过；T100独立复核及Chrome重验进行。未发送实服9D，不能称成交/存档验证。
