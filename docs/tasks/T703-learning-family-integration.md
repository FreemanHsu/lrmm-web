# T703 root原NPC学习族集成

目标是通过既有NPC267原菜单、费用预览/取消/确认、49/46/BE及A7权威结果，学习其他已经接入施放机制的角色技能；保持原共享锁、完整资产前像和异常恢复。T700仅纯原证/配置模块，T702仅会话/专项，root负责当前配置、可信provider、普通只读菜单政策、UI、构建/实服。共同bd72849，无agent实服权限。

84c1905固定只读四行SELECT已完成并正常console退出，当前1/2/3/7均prerequisite_group0/learning_sp0，learning_gold分别3000/5000/4000/4000；报告t703-learning-config-01，lease released。结果仍需与T700原证分类逐项核对，尚未开放新学习能力。不是进程内存或真实学习成功。

root UI参数化当前候选/收据的skill与名称；只允许1/2/3/7，完整expected只排除本次待学技能，不再因已学回避阻止其它技能。保持原HTTP形状、未知锁存/一次刷新不重发、晚HTTP/SSE和旧会话隔离。21 DOM组及transport通过，新增已学回避→另三技能预览/取消零POST/一次确认/错49不完成等边界。旧“skill2未知”用例改为仍未开放的skill4，保留跨skill回执拒绝；这是能力范围扩展，非放宽结果匹配。真实浏览器与实服仍待集成。

T702内部可信_skill_learning_paths默认只旧PATH，root将绑定T700被当前provider允许的精确路径。完整连续前向原菜单绑定context/entity/revision后唯一决定skill；客户端skill仅匹配，不能凭text、回退菜单或最终201推断。原Lua83/88返回上级分类不一致已记录，回退/跨分支清链重开，不修服务端。

T700原c2e5c66→e7eb1ce，T701原cc69c5f→e076535，T702原d9efda7→2fa8ba5已顺序集成。root full-source复验两套原件、6纯family专项、原包presentation24组通过。当前四行由classify_configuration按独立来源全部匹配（SHA f8adfa68efde5c4fbae11c90f0ca126dbdb08110af771868b523c53722fc9fc2），可信provider及paths开放1/2/3/7；npc_policy只新增74/83/84/88普通已证读菜单，201保持专用意图。root公共API/provider/policy实际类+假传输测试完成三条新增路径/权威回执；49取证丢弃末4B并显式redactions，不复制未初始化数据。学习相关84专项及新增1公共接线、capture4通过。

真实Chrome159离线family02通过：从正常NPC201进入三项预览，取消无写，再各一次mockPOST及精确技能/余额反馈；API/外网零调用，原page/dispatcher/UI未换。01三项业务断言通过但快速切换合成场景造成未加载完成图片被取消，console socket错误使整体失败；保留原报告。02每个新场景等待networkidle并增加本地静态监听队列后零错误通过，未放宽错误断言或改生产代码。证据t703-learning-browser-01/02。不是实服学习。

T701仅回避1–3级按原相同六槽/ef413/0088分支接原表现，4+和其它技能不同资源仍未接；root原包24组及full-source通过，不冒称新实服视觉。下一实际闭环优先学习强击→投入3SP→原7MP施放effect2→完成后恢复，不逐编号重复所有成功路径。

默认01在执行测试前因unit/browser同名test_self_effect_family_live模块被既有browser搜索路径抢先导入而停止，零测试，不计通过。root将unit改为既有命名惯例*_live_driver.py并更新当前源码冻结列表；历史T699源路径/报告原样保留，不重新实测或改历史哈希。无需改生产代码或测试断言。

T705独立只读复核未发现具体阻断缺陷：连续前向路径/共享前缀、回退清链、201经济保护、已有1再学2/3/7、写锁profile/path与完整资产前像、49尾部隔离；另4组无传输纯内存检查通过。无共享文件或运行环境操作。

T701表现增量已实际Chrome159回放核验：重用既有离线浏览器守卫与正常world renderer，载入T699原真实1lv2公开回执但置于明确标识的合成世界/epoch，无游戏请求；14次原像素写入，0POST，视觉到期不改权威效果、恢复终态不重播。root目视地图中的角色原动作/绿色原效果，截图红条标明历史回执回放/非实服。报告t701-level2-receipt-replay；不是新施法、Windows视觉或音频验收。仅改离线browser harness与证据，默认02运行期间生产/单元/JS不变。

默认02执行5696项/220.943s，仅旧49隐私测试仍要求“完全不创建capture文件”失败，JS尚未开始。新功能已改为只保存定义字段并对末4B显式脱敏；root把该过时文件不存在假设改为生产真实on_packet精确捕获数据/offset5 length4元数据断言，仍拒绝deadbeef泄露，业务状态/无发送/重复49恢复断言全部保留。不是删除隐私测试或允许原尾部进入证据。默认02失败保留，更新测试后运行03。

默认03已通过：冻结5cdfa00，5696 Python/230.297s及全部默认JS/缓存地图，无跳过。T700/T701/T702有限实现验收完成，精确binary补丁等价、增量bundle验证、只有可再生pycache/无独有var后清理三树/分支/附件；原学习实服仍交由T704验收，不把离线里程碑冒充实服。T704原9503a0a→0b0a3fc，root9新/5共享/7兼容专项及help通过，待有限实服。
