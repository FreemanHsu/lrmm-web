# T757 · 目标技能学习部署配置

root唯一操作权，基线941de09，当前游戏offline377、五游戏端口为空，无网关/Chrome。只进行一次固定SELECT两行4/8学习四列（LIMIT3检重复），不查账号/存档，不改配置/数据库，不进行游戏操作。使用既有check_learning_family_configuration.py新增命名target族，不复制认证/SQL驱动；旧默认self四行不变。凭据只在load_credentials和内存私有传输，不写报告。

T756已经确认原NPC267路径/价格和通用LearnSkill按命名rquireUpdateType/learningGold/learningSP执行；原MYD压缩学习字段仍未可靠解码。当前部署命名字段可作为本环境实际规则依据，须明确它不是原静态MYD解码结论。若group非0，需要另做前置链，不能删现group0守卫。只有精确两键、数值类型、非空以及console正常退出才结束核对。

实现和可玩验证后续根据结果分派，现阶段不标已可用/实际学习完成。root待输出var/t757-learning-config-01.json并归档hash，其他agent无操作权。

一次实际只读结果：4/group0/30000GP/SP0；8/group0/6000GP/SP0，精确两行、源hash稳定、console_logged_out=true。原报告完整归档docs/evidence/t757-learning-config-01.json，SHA 4562774c949c9f510968df08e6156688350248862a36c30897c17d56cec6fd0c。操作权已释放，无游戏登录/资产变化。根决定按原通用LearnSkill代码+原NPC菜单+当前命名字段实现本环境合法入口；原MYD字段未解仍保留，不伪写原静态一致性。三项配置族检查通过，旧self族查询不变。
