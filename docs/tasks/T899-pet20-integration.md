# T899 · 首个自有宠技20整合（root）

T894原资格/协议有限证据已f875714c集成并根复跑。复用配置工具仅扩固定pet20族，3dd90419当前29列SELECT结果全部与原一致；console正常退出/source稳定，见evidence/t899-pet20-config-01.json。包括技能20lv2八列、完整13属性及269/208种族1/唯一性，不称实服施法或运行内存。

实现下一步：原I技能面板自有活动宠269/208当前16级，20lv2/10MP/距8/每宠5000ms；正常怪物目标预览取消一次确认；现有99解析及BD对应宠MP双证，0随机失败/14抵挡按原结果，真实无效目标或无法排除自动施法归属保持未确认。不用主人技能冷却，不新增玩法或假减MP。原T894契约作为输入，root冻结具体公共接口后短期隔离实现；所有外部操作仍root单一权。T895回城当前只有限收束，不延后本功能覆盖到所有回城边界都通过。

## 本批整合与独审

T900 cfc1ec1a→82890b70，T901 cc8b48b6→63dab8df，T902 33c35a5f→fcdffaef；root审代码后顺序集成。public API/正常I面板、shared gate、OwnerPet后态观察、99/7B/7C/phase/ready及9A安全capture接线。45项pet纯/会话/真实Connection集成合成测试（18+20+7）；5capture专项通过。T901只读独审指出76替换latest会丢宠position_valid，root修为仅实际76 cell==target有效；新增静止可施放、移动不可施放、攻击经历不解除专项。

正常Chrome browser-01原13检查通过，但目检截图发现测试后续快照last_event_id=0导致面板正确拒绝旧快照，显示旧MP；修正合成快照使用当前event id并新增可见MP核对。browser-02共14项通过/3.976秒，root目检MP16/33及确认/冷却。两原报告及截图保留evidence/t899-pet20-offline，不修改旧报告或称产品bug。无实际施法/MP/存档/Windows证据。默认测试新增return-scroll与pet-target脚本，完整回归在执行（启动后76修复需专项另计）。

T903仅独立离线驱动，root拥有唯一实服操作权；无网关/连接。下一步一次真实结果，收回/恢复/重登及资产有限核对，绝不自动重复求成功。

T903 bc3aaad1→b49eea63已审集成；root将能力时间核验从整数改为契约允许的有限非负浮点（初次0不受影响），新增同组矢量。52项pet纯/会话/接线/驱动与21UI、55旧OwnerPet回归通过；未执行真实驱动。

默认01：6878 Python/259.367秒通过，森林原资源1项因未设LRMM_CLIENT_ROOT跳过（合成像素仍运行）；suite启动后76修复另有52宠相关及55旧OwnerPet回归，不冒称全套覆盖最终改动。默认JS在旧equipment UI代码片段漏载paintReturnScrollSource而停；root在equipment与pet_revive_scroll两测试加载原辅助函数，全部scripts/test.sh JS/地图段02 exit0（含回城21/宠21），未修改产品以迎合测试。

T903 actual01源86b4ee64：500入057→501入003，14实际移动，已到最后目标[35,189]但最后75保存cell[34,188]/target[35,189]；正常动画结束不等于服务器静止坐标。脚本在召唤/施法前拒绝，零8D/98，502正常offline。原报告保留var/t903-pet20-actual01，资产根核待。root有限调整驱动接受已保存003起点，必要接近后最多一次正常resync核真实新66位置，绝不写坐标、不在召唤/施法后调用、不重复98；新增专项。属于驱动前提补全，生产仍保守拒绝分段坐标。
