# T635：背包交换独立审查

只读审查root c3d6182加未提交session/UI改动，无实服/网络/配置/文件修改或重复测试。发现P2：pending早于socket写锁，写前两条匹配85可使未发送83误confirmed；root已增加InventoryTransfer私有写前证据门禁和实际写前完整pocket复核。

复核通过：写前包仅改变权威状态，不确认本次请求；前像变化拒绝写入并保守恢复。真实Connection.send在锁内调用guard，guard到write无await，因此不排斥write后drain期间的双85。私有标志不进public receipt；原3704拆合资格与数量逻辑保持。两个有针对性wholegateway测试覆盖零83不成功及drain期间成功。其它有限检查包括两槽前像/同ID/epoch、双85/full68/终态、UI取消和迟到HTTP、共享锁，未发现其它缺陷。

审查不是实服证明；真实交换和中断仍待root，完整客户端未完成。agent已停工。

T634 actual01有限独核通过：247原85槽3→5905/4→5904；248新68完整背包等于首交换后，后两个85反向复位。各单件附加0，全其它资产/完整六宠/技能任务一致；每个UUID一次POST/一次83计数/双85，pending→双85→confirmed。刷新无POST，恢复不重放。offline249/retry1、close248三role complete；report/raw/terminal SHA匹配。226源文件哈希复用root核验，不称独立重跑；首85中断/末次持久化SQL未验。agent停工。

## T636真实单证恢复独立复核

只读独核20原包：唯一830003040100、仅source3/85应用后cutpending；250初始完整68核T634复位保存，251新66/六67/68/43核交换后全资产。旧receipt始终unconfirmed，无补ACK/重发；其余背包、装备、完整宠物、属性、技能任务及GP1719915保持。Chrome三次只读零POST；正常offline252/零zone。未发现缺口，已停工；未核SQLserial，本次production api_post发起，正常UI沿T634证据。
