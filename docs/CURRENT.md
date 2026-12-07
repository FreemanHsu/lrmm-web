# 当前任务与运行状态

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成，不报百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。上批历史见 tasks/T538-542-current-history.md。

## 授权与操作权

主库 /Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程，HEAD以Git为准。root唯一实服/API/SQL/进程/缓存执行者；子agent离线实施。用户已授权所有测试服虚拟资产使用，不逐项确认；仍不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关玩家、不公开服务。按完整可玩功能推进，复用可靠证据，仅深挖阻碍闭环的具体未知。

## 当前运行与实际资产

无HTTP网关/在线角色/SQL连接。最新正常close144/login+manager+zone，offline145/retry1/zerozone，registry145ready；T539 wrapper3207退出0、自有四SSH转发清理、五端口18800/34005/33286/33167/33168释放。旧gateway99080已退出。T541前再次核五端口free、旧进程不存在；一次只读SQL71726退出0/normalconsolelogout，无游戏操作，registry145字节20次守卫保持。var/t539-root-lease.json及t541-root-lease.json均released。

slot2 1707120702：057/[75,91]、lv6、HP22/22、MP15、GP9100、storedGP4199999900、总4200009000。free24/SP1、技能1lv1/已分4、12背包、无装备/出战宠/任务；bag2普通8115×10、bag3普通5904×1及其余背包保持。六口袋0..5；宠5 resource278/lv35/variant1从库0取回，最新raw96..99为0，仓库items/pets空、容量60/60。完整最新public见 evidence/t539-pet-withdraw-recovery-01/report.json 的 before_normal_close.state；下一前态 evidence/t539-offline-final-state.json。旧142/139不是当前状态。

T541/e7c89f9真实九SELECT最终核六口袋/空库，目标serial7716543578150952972由T538库0回口袋5，余五完整所选行、角色serial、全六唯一serial集合保持。报告 evidence/t541-pet-withdraw-save-01.json，root重算 tools/review_storage_pet_withdraw_save.py 与 t541-root-verification.json：69源/current/Git、20registry守卫、正常logout通过。仅所选存档字段/编号连续性，非全成长/时效/其他资产SQL或原子性。旧143单证取回收据仍未确认，不由SQL补ACK。

arlen1707 slot0最后120/111/[144,127]/GP4169224835；slot1旧复活与806购买已执行，均历史无新登录。不重发旧经济UUID，不补偿存入100GP。T539已用UUID baad66be-c3e4-4e75-b9e8-7831e691ba6e。

## 已验子范围与边界

T531普通宠正常存取双证通过，刷新显示修复42afc89及T526 Chrome03实际快照离线回放通过（非新实服成交）。T535真实存入目的单证cut→141恢复、T537独审和T538后态SQL/serial连续性通过。T539真实143生产67目的单证cut→144自动重入、全118非地址raw恢复/其它五宠和所有非目标public保持、3232.828ms无重发；旧receipt仍unconfirmed/prior_session，首次目的raw96=40保留、新raw0不覆盖旧证。T540独审无阻断；T541现补齐最终SQL/serial回迁。实际拒绝、其它宠物机制仍待，不称完整仓库或完整客户端完成。

T536/894a90b U背包/T宠物入口已实现，Node焦点保护/状态保留通过，未做新的原版/Chrome按键验收。默认最后3152361：4399 Python+全部Node/资源/地图轨迹通过无跳过；后续相关专项：T539 root25、T541 root8（2.286s）及各实际预检通过，不重复无变化全套。

## 当前任务与下一步

root：取回恢复+存档子里程碑已验；T53954fc452→f157f62、T541a124f5→e7c89f9完整binary patch/独有提交/无未保存成果核验、证据与verified bundle归档后，两工作树/临时分支/附件已清，evidence/t539-541-worktree-cleanup.json。T540独审停工无树。

T542普通单行购买合同已交两文档并主审：research/ordinary-purchase-contract.md、tasks/T542-ordinary-purchase-contract.md。下一批立即实施通用profile/model/codec及数量UI，root集成共有会话。复用806既有验收，不再复制固定商品类；maxCnt0→1，单堆完整容纳/首空，tax100整数价，旧收据与恢复无重发保持。未知生成profile/非100税/随机时效/多行保留明确未覆盖范围。实际现有地图目录与选定普通堆叠候选配置由root有界取得，不将出售profile冒充购买资格。

## 里程碑清理约定

每里程碑先核子任务停工、成果验收集成、完整binary patch等价（含继承独有提交）、无未保存或独有产物；归档必要var证据及verified bundle，才清任务树/临时分支/附件。保留main、当前主集成、活跃/待验/用户分支。不仅按祖先关系删cherry-pick分支，不重写历史。T522–531七树、T532/534两树、T535/538两树已清，证据各自 worktree-cleanup.json；T539/T541两树本里程碑已清；T543/T544活跃树保留。

T543模型/codec/profile、T544数量UI已分派独立树 /Users/jun/.codex/worktrees/t543|t544/lrmm-web，base10f049d，仅离线实施；root拥有shop_purchase_session/shop_session/standalone和公共合同接线。接口见任务分派及下述合同，原806兼容不重做历史成交。

最新购买接线：T54325192ec→901b363、T544795f1e4→48936ce已主审集成；root282988b新/api/shop/buy、trusted profile/原版首堆首空/完整双证、共享锁和恢复无重发。当前provider仍仅806。root默认4560项/147.529s+全部Node/资源/地图轨迹通过无跳过；T547实际Chrome离线02通过，非实服成交。T549独立复核进行中（只两新报告），T548只读3704配置driver离线准备（只三新文件），无外部操作权。T54650720d6→92e81b1目录探针集成、root15项通过，准备root唯一实际146登录/057靠近90/单9B/正常147下线，计划尚未发生。T543/T544/T546停工树保留至相应验收边界。

## 最新运行更新：T546失败后offline147（取代145）

实际source4ae06cd，唯一146/slot2入图，完整资产与T539一致。发送两次72、第一条75=754b5b515ce6b7d70f证起点75,91/目标81,92；第二条目标80,92没有75确认，生产5秒超时后探针禁止自动重入并正常close146/offline147/retry1、registry147ready。wrapper77470 exit1，五端口实际free，lease released，无HTTP/在线/SQL。单9B尚未发、无9D/9E/F7，背包/金币/宠物未观察到变化，角色保存坐标未知，下一新66确认，不能仍断言75,91。最新前态evidence/t546-offline-final-state.json，SHA217dcbd1a666e1be7ef83269bf42a48a0df7ae4dea0162a924c624918bf6150e；完整失败原件t546-shop90-catalog-01。错误没有当外部阻塞，下一修探针规划使用旧起点导致反向短目标的假设，并用下一入图恢复位置/继续实际目录；不改生产移动语义、不同步伪造到达。

T549独立经济复核已接受当前范围、无阻断（74纯Python/47JS/13内存检查），两报告已交。T548固定3704只读22字段driver主审/root13项通过，准备在offline147执行一次查询；即使字段符合也只条件批准，目录交集/真实购买另验。

T548 source8b823b7已实际执行一次固定SELECT，3704type2/max999/price10000/restrict262，其余所选生成条件均0；23源/Git与3次registry147字节守卫通过，session29328 exit0/normalconsolelogout，lease released。原件及root核验已归档；生产仍仅806，等待T550实际目录。T550独立树/Users/jun/.codex/worktrees/t550/lrmm-web、base8b823b7，正在有限修复T546探针从旧75起点规划反向短目标，准备新148入图恢复位置/真实目录/149下线；这仍是计划，不冒称已发生。

T551根审追加发现原客户端mode0结账单行亦需1空槽；T549基于T075跳表/48d2f0复核确认。UI及公共HTTP锁内已补门禁，纯后端模型仍可表达满袋合堆；143购买Python+48JS通过，修后Chrome待运行。T548真实配置不受影响，3704仍未生产启用。

## 最新T550实际目录恢复：offline149（取代147）

sourcee925291，148新66实际保存坐标81,92（未猜旧75,91）；两段72均收到匹配75：81,92→93,97，下一75真实起点93,97→94,98，reported_near通过，实际NPC90/index16单9B→9C44行/tax100。3704当次slot14/base5000，重复806行保留。完整非位置资产/六宠保持，未任何交易。正常close148/offline149/retry0、registry149ready，wrapper27139 exit0、五端口free、lease released。当前最后服务器运动起点93,97/目标94,98；不把估算到达当保存坐标，下一新66核。完整原件t550-shop90-catalog-01、root146源/current/Git和原包核验t550-root-verification，最新terminal t550-offline-final-state.json SHA02dba30b12a788a2d790ed7b710dbe22d4f030d9549dc31deed437cd354dfa20。

root依据T066+T548实际22字段+T550实际目录将3704加入通用可信profile（max999），不硬编码目录槽或价格；准备真实数量购买闭环，当前GP9100不足2×5000，需先通过既有仓库取款功能取得测试预算（用户全部虚拟资产使用授权已覆盖），不通过DB改钱。原空槽门禁已T551恢复；当前只是代码开放，未称3704成交通过。
