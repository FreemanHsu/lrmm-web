# T1154 · 首次实际口袋脱下独立有限验收

结论：本次唯一正常4D脱下及完成后恢复/正常退出，原包、完整资产与冻结源码在本范围内通过独立重算。原report保持 `observed_pet_unequip_recovery_requires_root_review`，没有改写报告或重做交易。所有操作权已released；本审仅读磁盘，无HTTP、浏览器、服务、进程查询、SQL或游戏操作。

## 原始交易与四段证据

791离线前态→792正常选slot0/arlen1707→唯一 `/api/pets/equipment/unequip` →793完成后新入图→794正常退出。完整请求恰login、characters/select、unequip、resync、logout五POST，全部HTTP200；零移动/NPC/购买/召唤/召回/技能，无第二次脱下或自动重穿。

792实际原包严格有序：

|包|原正文|实际收据sequence|
|---|---|---|
|85返还|`8511017d0e01000000a08c00000000`|16|
|BC前段|`bc0f0000e500d600f400e5002a002a0087003704bc015d78ef005d78ef0000`|17|
|4C移除|`4c01050000`|18|
|BC后段|`bc0f0000e500d600f400e5002a002a0087003704bc015d78ef005d78ef0000`|19|

两BC字节完全相同，但不同原接收时间、独立17/19序号和各自完整owner SSE均保留；第一BC的当前装备仍3709，4C之后才变0，第二BC才confirmed。重新调用真实四段模型/完整原包生命周期生成的完整proof与原report规范JSON逐字段一致。捕获的9条业务SSE逐字段匹配原journal，库存before=null/实际item、三个owner事件的时间/sequence/完整pets和四次进度收据顺序均核同。原包行号只作本地重放，不冒充RX序号。

当前首空由实际完整背包计算为17，不是原穿装袋23。返回完整八字段为slot17/item3709/count1/option0/option_level0/duration36000/synergy0/synergy_level0。本次四aux与固定SHA的T1137已知普通源一致；产品收据 `hidden_source_fields_verified`仍false，不把67声称为隐藏字段证据。未捕获原始出站4D正文；发送依据仅精确唯一guarded POST与792 `zone:send:77=1`，无wire事务号。

## 完整资产与恢复

fresh、cancelled、before_confirm、confirmed、reloaded、before_resync、recovered、before_close八个阶段均重放完整PetLifecycle，并独立重算全部资产比较，与root原checks一致。额外逐字段检查完整库存：仅新增袋17完整返回记录；九个既有timer仅duration变化，六个口袋timer各减5，三个角色装备timer各减4，累计资产观察窗5.585328750133514秒；其余库存字段保持。GP始终4169084835。

八宠原120B逐一比较792→793：仅目标1:5 offset102/103/104/105由装备字段归零，其余七宠全部字节相同；目标其它116字节也相同。两份实际BC的14统计和synergy均与fresh相同，没有本次HP/MP下降；这不修复已有活动宠vital回退债，也不证明经验收益。恢复新67/68完整decoded与当前结果/返还八字段核同，不用于补旧ACK。

每代原66、八67、68、43、44、4A、46均重算；46保留已知同时间双捕获原行不合并。总原包34行，792为15条完整入图加4条业务，793为15条新入图。取消前后计数相同，硬刷新前后计数相同，五POST白名单与原零POST标记共同闭合；793只有认证64/69、没有77，旧四段收据只带prior_session历史。

## 来源、身份、关闭与时间窗

执行提交 `b0ee2b6dc2549160e04e55e96a6c702aa3777ead` 的344份执行源全部与磁盘/原runtime source map核同；328 tracked逐文件git show核字节，另16份为7个var封装/助手与9个生成web资源，全部单列冻结，不冒称tracked。独立结果与原source-freeze01.json一致。212个后端源另逐字绑定加载提交 `b129fe504e07c2d638bac604ba47810ee06bd899`，deployment/runtime的source、HTTP和asset元数据核同；没有访问网关或重新核运行进程。

实际auth metadata白名单提取50条；初次792 selecting与793恢复的auth_progress重算通过，固定角色/地图、原792完整login/manager/zone close、新entry/认证归属及root恢复证明一致。鉴权metadata只记录64/69发送，不能用其缺少77否认业务或伪称抓到4D出站。

原lease为UTC精确600秒，开始在签发120秒fresh窗内，执行9.442392秒并在lease内完成/释放；root/slot0/预算真类型、wrapper/base/runtime/deployment/报告SHA及791离线前态核同。794 terminal和另存offline-after均为world=null/latest=[]/pending=null、ready/connected=false、zone0/handoffs=[]，last_close精确epoch793/complete=true/roles login,manager,zone；released lease绑定同报告与close。

最后online `before_close`后无任何新原包，也无receive protocol metadata，唯一尾事件为id170/epoch794/offline。没有晚到经济包被最后快照遗漏。

## 产物与边界

`audit.py`/`audit-01.log`/`audit.json`保存完整重算；`auth-metadata.json`只含白名单认证/关闭元数据；`check_final_bindings.py`/`final-bindings.json`/`.log`补核保存的lease与来源稳定性；`execution-source-binding.json`列344源及16个非tracked路径；`manifest.json`保存输入和审查产物SHA。两轮均首轮通过，没有隐藏或覆盖失败。主库原件SHA在检查前后保持：

- report SHA256 `b946f575ce59deb59a1cb1244f2cf207d2bc47fe03ce60511b00e47d4166282b`
- packets SHA256 `d4aebd9a3c6d0cc6540f5a131d8d78ceeb8ab2027048b33dc9921dff467bda22`

复现仅运行本目录 `PYTHONDONTWRITEBYTECODE=1 python3 audit.py` 和 `check_final_bindings.py`；它们读取当前主库，后续若已归档/源漂移须先对照冻结SHA，不可直接当新的实际证据。

本结论仅此一笔正常脱下、完成后恢复和正常退出。随机失败、真实拒绝/部分/非原子异常、其它物品/活动宠、SQL保存、Windows对照、长期持久化/收益及既有vital债均未验。没有图片或Windows视觉等价结论。有限交付后停止。
