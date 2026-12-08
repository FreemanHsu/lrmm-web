# T747 · root自有宠物用药正常流程验收

状态准备中；没有新游戏登录。依赖T743纯机制、T745共享会话、T746正常用药组件与root接线。root唯一实服/API/SQL/Chrome/进程/配置操作者；全部测试服虚拟资产已获授权。本次只准备普通3704给登录后重新核实的一只受伤自有出战宠，数量1，取消零请求、真实85减1与对应宠BD双证、完成后恢复only64/69、正常下线与重新选同自有角色核源槽数量保存，再正常退出。无购买/移动/技能/战斗/召唤，不根据历史值直接消费，不重试不明结果。

最近T742历史source3704槽18×985与活跃1318受伤仅为可用性线索，运行必须重新查完整快照、可信capability、完整源记录、活跃slot/generation/resource和当前五属性。无合适对象则停止且记录，不伪造伤害。所有背包/装备/宠记录/金币/成长/任务差异保留根审，时效与自然HP/MP单列，不能整体忽略；实际MP药/其它族项、拒绝、未决恢复及精确SQL仍为欠项。

复用OwnedSession写门禁/原包/快照/截图/退出，新增select_owned_character只做离线网关检查和精确新roster行选择，无建角或自动登录重试；旧驱动不重写。test_pet_stat_item_live.py由root持有，--execute及gateway-pid显式独占，fresh var/t747-pet-item-actual目录，现场通过正常组件按钮确认。当前只离线准备，待合并专项和normal Chrome检查后冻结源码执行。

## 集成与离线根验收

T745 0fba5bc→ef3b735共享会话、T746 da8b55a→e6c391c组件已顺序集成。正常背包增加“给出战宠使用”入口，当前源槽与自有出战宠预览、取消、确认、共享互斥、页面关闭与恢复历史接线。根重跑25项后端、24项组件、18项拖放、6组昏迷术接线和正常面板测试通过。T748独立六组合探针通过，无限定范围缺陷。

Chrome159离线正常页15项通过，4.74秒，145静态请求，无实际游戏请求/错误，浏览器关闭。evidence/t747-pet-item-browser-01保留原report和三截图，源hash逐项匹配当前工作树；原report保留当时HEAD ef3b735，不改写成提交后重测。root已目视preview：源槽18、HP补充药水、明确自有宠和满值仍消耗提示；该截图裁切为功能区域，所有数值为synthetic。此结果只验接线，不冒充消费或保存。待冻结默认检查与一次实服正常闭环。

默认冻结d5d7310：6195 Python/250.936s通过、零实际跳过；首轮JS在旧装备抽取夹具缺paintPetStatSource停止。两旧夹具改为载入原生产函数，未改断言或生产代码；24装备/19卷轴专项及全部默认JS/缓存阶段11.028s通过。原首次失败日志与复验hash见evidence/t747-default/report.json；不声称首次整条命令通过，不重跑未变Python。五端口已核空，无本库网关占用；准备root独占启动。

## actual01有限结果与异常

冻结c1a4865，root专用21467/21466/21461；新369仅普通3704槽18×985给自有出战0/resource1318。预览取消零POST，唯一84，真实bd000a34ed→HP60724和851201780ed8030000000000000000→源984，confirmed。370完成后恢复only64/69、正常offline371；重新正常选择同角色372、源984仍在，正常offline373。没有移动、购买、战斗、技能、重复经济请求。

重要差异：用前HP41301、use_result60724，但恢复370/重登372完整67投影回41301。不能标HP持久化通过，未再次使用物品。原report仍为observed_confirmed_requires_asset_review，原始raw/四图完整归档evidence/t747-pet-item-actual01；T751独立核原包/解析/服务端写入来源。三type1装备恢复−1/重登−2，六type2背包恢复−3/重登−4另列时效；其它完整资产待root最终核对。

normaloffline373已核，own gateway/SSH/wrapper均停止，五端口核空，lease released。T745/T746已预归档exact patch/独有日志/full bundle，当前保留至差异审查后有限里程碑结案。

root离线审查脚本tools/review_pet_stat_item_evidence.py核206来源hash、实际即时全资产仅源数量和目标HP两差异、恢复与重登十处差异（源数量+九时效）、真实67与BD回退、八次HTTP200、两个正常退出。首版审查器错误假设differences会递归数组，实际按整个stats数组输出；已改比较完整数组且只准HP索引变化，未放宽其它资产。见t747-root-verification-01，持久化差异仍open。

准备一个区分路径：同一共享driver增--normal-logout-first，仅当前双证confirmed且同entry可直接正常退出，再重登核HP和数量；零/api/resync，不重复不明操作。actual01的主动恢复发生在两次正常退出之前，不能证明“直接正常下线”保存结论。该新路径先离线编译/help和原两专项通过，实服尚未执行。生产未改，不重跑不受影响的完整默认。

## actual02直接正常退出对照

冻结46d0da5（生产未改），fresh374唯一普通3704源18×984→983、宠0/1318 HP41301→60724。正常预览取消零POST、唯一84与真实85/BD，pre_logout仍60724；**零resync**，正常offline375，再新选角376完整67/BD仍41289→41301，源983保持，正常offline377。root复核206来源/两处即时资产差异/十处重登差异（源数量+九时效），原包与正常动作顺序及所有HTTP200；见t747-root-verification-02。原直接正常退出路径也存在HP保存/加载差异，不能把此前问题仅归主动abort。停止继续耗药，不标HP持久化通过。

T751独立原证结论：SetAsyncSTS实际写B+0x76，67与保存同H+0x72（H=B+4），未发现静态药品专属不保存规则；退出保存/运行加载具体分支未知。报告保持actual01范围不改历史结论。两独有var文件已原字节归档evidence/t751-original-source；root准备一次限定arlen1707/owner1/slot0的宠0/1318 HP/MP和普通3704槽18数量的只读SELECT，区分数据库与重加载，无追加游戏操作。

一次固定只读SELECT已执行（3874d09），当前自有目标同owner/角色名/slot/resource及唯一性检查通过，DB HP41301、MP346、3704源18×983；console_logged_out=true，五输入源码hash与冻结提交复核通过。见evidence/t747-selected-save-01.json。它位于重登后的normaloffline377，不能倒推第一次退出保存时HP，不是事务/存档屏障或崩溃耐久证明。现存资产结果已知；保存/加载根因保留欠项，不继续耗药。正常用药入口增加已观察到的HP重登回退提示。

T745/T746有限客户端实现已根验收（真实当前85/BD双证、正常预览取消、正确呈现新entry、无经济重放），不代表完整E05/D06或HP持久化验收；缺口与全部证据已交主库。两树可按exact patch/独有日志/full bundle核验清理，T751后续问题不依赖留树。
