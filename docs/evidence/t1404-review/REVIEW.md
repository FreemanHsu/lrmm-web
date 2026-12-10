# T1404 普通808实际有限独审

结论：`independent808_actual_verified`。仅离线读取实际原件与既有纯模型，没有调用根外壳、网络、SQL、浏览器或服务。原报告保持不变。

## 实际业务与完整资产

- 8条实际请求全部200：login/select/open/buy/close/dye/resync/logout；零移动、零回城、零额外购买或染色。
- 859当前NPC资源66、实际catalog槽2，普通808数量1，首空袋13；真实85 `850d01280301000000000000000000` 与BE `be20ce7900`，GP7982724→7982624（100）。完整返还行八字段来自85；没有沿用旧807商品槽或价格假定。
- 唯一FC `fc00a056` 把23017变为22176，85 `850d00` 清空同一源13；实际公共收据confirmed。根与flow共四份proof都从真实请求和原包重建，并逐字段canonical比较；没有只读布尔作为业务证据。
- 35原包：859完整入图15包+9C+四业务包；860完整入图15包。每次均含66/43/六67/68/44/4A/两46/两6A。11份去重完整快照（含未验证候选、独立根前像、边界及恢复末态）按当时实际请求前缀重放Dye807Assets(item=808)，fresh只带两条认证请求。六宠完整原记录无变化，18项最终库存、装备、技能/任务/44、owner14stats与其它保护资产通过；owner14stats为[0,17,5,15,5,3,3,1,5,0,73,15,73,15]。
- 856上一807实际末态→859 fresh全保护资产核同，宠物跨entry按既有严格映射检查；不把旧T1377购买后缺失公开边界补造成新快照。旧T1377 failed报告SHA/status另核保持。
- 两次取消与硬刷新零POST证据来自实际请求日志和刷新前后send/收据完整一致；860恢复send计数重置，没有业务重放。最终在线之后捕获raw尾为空。

## 所有权、退出与来源

- 从现存事件日志限定2.43MB窗口仅提取白名单元数据；初始认证事件逐ID核原件，独立调用既有纯auth_progress重建859完整关闭→860 manager1/当前角色111恢复，结果与保存证明一致。
- 861 offline完整transport.last_close860，login/manager/zone完整关闭；fresh独立offline-after全部身份/连接字段与终态相同。活动租约绑定实际runtime/wrapper/sourcecommit、slot2/角色、300秒/12move/500GP/单buy/dye/resync，整个实际观察在租约窗口内；最终released且报告/raw哈希、动作数量对应。
- 正常部署857旧offline→858新offline来源链SHA绑定；deployment和runtime两次offline读取仅bridge_ms前向不同，全部其它字段严格一致。
- 593归档成员逐路径/大小/SHA核原report source map及members清单；569 tracked成员逐git blob核执行commit04c9e6cea16483b7b15a5ee2e72ac6931734b8fc，其余24份var由原归档完整绑定。执行纯代码重放前593当前源亦逐SHA核同，不以当前HEAD代替执行commit。

## 首次审计失败及边界

`finalize01.log`保留首次失败：本审计脚本误要求deployment/runtime两次offline快照连bridge_ms也相同。实际仅2329157378.8935→2329175159.475875变化；原脚本留在finalize-before-clock-check.py。修为其它全部字段严格相等且bridge_ms前向，finalize02/03通过；这不是实际流程失败，也没有修改任何实际原件。

没有执行808所选保存。活动宠生命跨entry欠项未解决；没有活动宠并不证明修复。使用生产纯parser/model与捕获公开状态，非独立网络抓包；零POST以受控请求日志/counters为界。PNG由root另审，本报告不声称独立视觉检查。未扩大旧45/BC、timer或生命例外。

## 可复现产物

- audit808.py：原报告、35raw、四proof、逐快照资产/请求前缀与末态检查；首次结果replay01.json/log。
- finalize.py：完整归档/git、前件、认证、runtime/租约/终态绑定；filtered-auth-metadata.json仅白名单。
- audit.json：给所选保存外壳的真实独审结果。SHA256.json覆盖本目录交付（不自包含）。
