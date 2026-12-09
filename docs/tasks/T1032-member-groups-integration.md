# T1032 · 八组与子集移动公共集成

2026-12-10，root负责公共接口/正常页面与唯一实服操作权。原证T1027、UI T1030基线5524fa30交付17a2bf99→主库4995d4a0、纯计划T1031交付953da86d→9ef4ecb5。无第二实现或改服务规则。

## 玩家流程与有效接口

正常同一成员面板提供八组恢复、任意勾选和保存到组。1–8都可改写，反引号独立动态全选。偏好保存本地origin+公开角色type/name，严格版本/最多8×4槽；模板不存generation，恢复时显式解析当前身份。选择身份被冻结，死亡/替换/同entry失去ready即整组none，不自动恢复；新entry仍默认all。立即本机保存、勾选反选、任意Ctrl和焦点保护是网页适配，不冒称原mpc写盘时机/鼠标控件。Ctrl+数字仅画布焦点，普通可见保存入口不依赖浏览器拦截保留键。

正常地图点击显式路由：all旧72；single旧73/74；subset独立`POST /api/move-members {epoch,actors:[{slot,generation,target:[x,y]}]}`。仅2..4严格有序不同当前成员，slot0主人、1..3宠0..2。generation不入原包。即使显式组有全部四人也逐73/74，不偷换动态all。none/非法组零POST；普通攻击复用同一actor集合及每个7A前后revision/身份守卫，技能物品仍显式目标。

子集按原owner先、宠槽顺序：首参与者点击点，后续宠activeSlot偏移`(x+slot-1,y+(slot&1))`。每人按自身碰撞channel和有界原native路径规划；任一路线缩短、目标越界或不通行整组拒绝，不夹紧、不漏成员、不扩大步数。当前远点可能需点更近目标，不宣称已有任意远点自动分段导航。

## 公共发送与恢复边界

一次motion ticket、一次request_lock，全部roster/生命/碰撞/epoch/entry/连接/共享技能经济锁门；每条原73/74在真实Connection socket锁内重验全部所选成员，owner prepare仅一次，纯宠kind pet_move不能授主人运动施法资格。不是原子网络命令，不承诺全组同时成功。

只有实际write gate才arm该成员等待；`sending`屏障保留至最后write返回，早到未发送成员75/76不能确认。同当前T不等不存在的启动ACK；请求回复提供实际`waiting_slots`。每个已发成员仅清自己的普通攻击，未选成员不跟随。任一发送/上下文不明停止后续写，记录attempted/written_slots，恢复只关闭捕获且仍拥有的连接，不重发整组或剩余成员。

网页三种移动共享HTTP在途门，旧响应只能清自己的Set/token。子集初始保留全部所选槽直到当批即时`wire_update`或HTTP实际waiting集合裁减，覆盖POST与write前目标正反变化。匹配原请求/代次/新revision/目标才确认；即时确认不推进动画。已确认revision必须进入延迟投影后，页面才判断到达或停步，不能用旧中间停止冒充本段完成。部分发送提示跨reconnecting/ready保留。

## 有限验证与原失败

T1030新17组/旧14选择/14刷新/7攻击及其他定向；T1031纯Python44、Node子集/旧单全选。root主库18子集Python（含11真实Connection合成writer）、42移动会话及38主人运动相关检查通过；这些集合有包含关系，不相加为独立总数。Node子集transport、实际页面progress函数和真实资源navigation通过。正常隔离Chrome新15项、旧22项通过，430宽无横向溢出并目视；均无实服POST。

初版root Connection夹具替换zone后未更新原fixture绑定context，18项中3失败/5错误；修正仅测试绑定，第二次18通过。独立审查发现早76同目标、延迟update被淘汰、正反waiting集合、旧中间停止越过投影屏障；分别修产品并保留可重复合成检查。首浏览器命令输出目录不合既有prefix门，未启动浏览器；随后正确独占目录运行。原失败日志保留evidence/t1032-root。

此文为离线集成边界；真实73/74子集路线、恢复保存、原Windows与真实组合普通攻击尚未验收。下一批root fresh核服务、操作权与资产后复用OwnedSession/现召唤召回原语，禁止把本报告作为实服通过。

完整默认30763813：Python7670/7跳过通过；JS在旧party_navigation:106发现新projectionPending门广用于旧all模式。root收窄仅subset（旧all/single已有延迟ACK等待），未改夹具；该项及全部默认余段exit0，最终Chrome0415通过。原整命令exit1保留，详evidence/t1032-root/default-regression。
