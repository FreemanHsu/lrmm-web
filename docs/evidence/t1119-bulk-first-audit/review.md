# T1119 · T1114 actual01付款前失败独立核验

结论：保留原 `status=failed / One actual current9C required`。这是有限驱动把同一9C两条捕获记录当成两次响应而停在付款之前；没有C7/9F/C3、经济资产变化或恢复成功结论。正常close成立，无需将failed改成成功。真实单次NPC28服务读取已观察，但不算批量复活代表流程通过。

## 精确运行范围

执行源09e566751def98117d0e1690c81e0b32807e06af，加载源90abddd8249d2f2eb57bc1cc2134661f5d466ea4。545执行源和207加载源逐文件SHA与当前只读文件全部相符；runtime绑定执行源/加载源，lease/runtime/原report/RX SHA交叉相符。原报告capture的source_hashes_stable=true另独立核实。

2026-12-10T00:15:05.038100Z至00:15:17.936363Z，共12.898263秒，处于00:14:50.321276Z开始的600秒lease内。1次login POST，778 manager_auth result0后既有认证允许一次自动重试，779 manager_auth result1；1次准确slot2/1707120702选择，3次主人移动目标[100,109]、[104,106]、[105,106]，1次/api/pets/revive/open，1次正常logout，共7POST且均HTTP200。无重复业务、PAY/CLOSE/resync，也未使用12步/45396GP/1付款/1恢复预算中的付款或恢复。

## 9C双记录来源

44行原RX中第43、44行均严格相等：epoch779、received_ms2287411690.968、data=9c060064（NPC6/mode0/tax100）。最后packet_counts中zone:send:155=1、zone:receive:156=1。服务投影revision1，request_id精确匹配唯一OPEN。既有Standalone在on_packet通用白名单514–516记录0x9c，之后observe_npc_service的revive pending成功分支312–317再次记录同body和同传入t；因此一次收包产生两行。另46同样保留skill_capture带redactions=[]及通用捕获两行，与已知初始section处理一致。

不能把日志行数直接当物理响应数，也不能泛化去重任意业务包。后续修正应只在已证明的这类捕获来源、完全一致tuple及独立receive delta1/服务收据一致条件内处理；异字节/时间/epoch或计数不符仍拒绝。

## 原包与完整资产

原RX 44行：66×1、43×1、67×6、68×1、4A×1、46×2、44×1、6A×20、75×3、6D×3、77×3、9C×2。无BE、A4、85、BC、BD、B6、B8、6E。独立重放entry_proof、原始六67字段和完整120B/hash均与最后口袋投影相同；每个有world的记录快照从fresh到root_failed_current都经全保护资产检查。六宠仍为口袋0..5，无活动宠；槽3资源341/Lv38/variant1、槽4资源327/Lv38/variant1，未复活。金币8004626始终一致；主人14项stats始终[0,17,5,15,5,3,3,1,5,0,73,15,73,15]。背包/装备、技能/SP、任务、技巧/原44、宠完整源/代次及所有已解资产保持；变化仅已授权移动/地图可见实体，不作未映射字段保存推断。

终态zone发送计数精确64×1、69×1、72×3、9B×1，无C7(199)/9F(159)/C3(195)或其它经济操作。heartbeat zone:send:None键缺省为0，单独核为0（不混入业务计数，且满足<=24界限）。该证据是已核packet_counts+唯一HTTP意图+原RX及资产一致，**没有出站原C7/9F/C3字节抓包**。协议metadata本来只落部分zone opcode（standalone.py394–395），不可把其未出现业务opcode误当独立完整出站抓包证据。

## 拥有权、关闭与限度

报告认证边界与bounded原journal metadata交叉逐条相符：777离线前像，经778完整login/manager关闭后，779 retry1选定相同角色。所有world阶段epoch/entry_generation/transport一致，无切图或替换连接。终态phase offline/epoch780/retry1、world=null、latest=[]、pending=null、ready=false、connected=false；transport.last_close为{epoch:779,complete:true,roles:[login,manager,zone]}，zone_connections0/handoffs[]。终态packet_counts与失败前最终world一致，无失败后暗中业务；normal_close_verified=true、ended_offline=true、root_action_required=false、errors=[]。root后续lease释放和offline artifact的hash记录于release-files.json，另逐字段核release status=released/ended_offline_epoch780/actual_C7=0/GPspent0/moves3，offline-after01的epoch、phase、close、packet_counts与终态一致；本agent没有HTTP复查或任何实服动作。

完整观察与sanitize metadata见evidence.json。audit-01.log保留审查脚本首次失败：误以为journal protocol事件包含所有zone业务；按已核源码选择性日志语义修正为packet_counts核全业务，audit-02.log通过。不是产品失败修复，也未改原actual记录。

未重做历史认证研究、SQL、浏览器、服务或后续恢复。600秒过期的prepare01未执行属于root另存范围，本核验只覆盖actual01上述原包/资产/关闭，不借历史prepare状态推断新操作。全部输出仅本tmp；完成停止。
