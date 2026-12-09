# T1048 · 快捷栏输入来源

基线e133ff73（派工合同提交后以实际共同基线为准）；子agent必须gpt-6-astra/high，独立codex分支与规定worktree，无实服/凭据/HTTP/服务/共享缓存权限。

必读CURRENT、CONTRACTS当前索引、FEATURES双队列、T1047、T708及相关quickbar代码/tests；原事实T708已核F按下沿、鼠标与F对普通药区别，技能F只是选择。本任务只传输入来源，不发送任何游戏请求。

文件归属仅web/quickbar-ui.js、tests/js/test_quickbar_ui.js及本任务文档。冻结接口：onActivate(binding, source)，source只允许字符串`pointer`或`function-key`；activate(index, source='pointer')默认保留既有预览，未知source拒绝；只有经过现有焦点/IME/repeat/修饰键守卫的F1–F10路径传function-key，鼠标/可访问按钮与程序默认调用传pointer。binding三字段/localStorage/MIME不变，禁止来源落盘、禁止自动施放/transport或全局监听放宽。

回调仍同步返回{ok:boolean,message:string}，异步业务由root集成适配器负责；组件只显示已提交/等待消息，不造已确认结果。增加清楚的正常提示：F对当前唯一成员使用普通药1件（满值仍消耗），鼠标进入预览；限制范围由集成层提示，组件不写物品规则。不要修改index/公共接线或其它组件。

有限检查输入来源分离、默认/非法来源、F1/F10两页、IME/repeat/焦点、pointer零直发、存储/MIME不含source，复用现套件。交付commit、原失败与最终日志、精确文件列表；只能待root验收，不集成/清理，不派子agent。
