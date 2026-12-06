# T171 纯创建意图与原27B正文
root基于6ba1487加T168名字策略实现gateway/character_creation_intent.py，未联网/未发05。

只接实际CharacterCreationDraft和固定CharacterNamePolicy，点数必须分完、旧draft失效拒绝、name校验原样；05+13B record(type/四属性/剩余0/head)+slot+12B名字，共27B。短名字尾部固定零填充是网页确定性策略，原短名尾不保证零；12B满名不追加第13B。
prepared→begin核epoch/id→pending；仅当前上下文已知05接受，0=created_unverified、1=name_taken、2=slot_occupied；终态锁存，unknown parser抛错后owner必须finish_unconfirmed，迟到结果不能解锁重试。observe_list整表严格02，仅slot/name/type一致记listed，状态仍created_unverified，绝不当SQL持久化。
root12项纯测试、T172独审14项与相关71项合跑PASS。尚无API/Manager05发送/正常UI提交接线；owner必须共享锁内重新核当前client/phase/02/03、空槽、draft和单意图，在写前/await后核上下文、关闭时锁存未确认；prepared快照不会跟随draft以后变化。真实policy成功到27B的原资源集成仍须加assets验证；完整中文名及原Windows输入待补。
