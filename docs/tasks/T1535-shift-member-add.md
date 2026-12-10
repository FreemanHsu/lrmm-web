# T1535 Shift 添加当前成员按钮

共同基线cdb4bd7a；root在25ea4c2a之后集成候选。范围只有成员选择组件、既有JS检查与既有正常Chrome选择验收片段。没有新API、网关、素材、场景hover或实服权限。

原1707证据T1532：DirectInput系统键盘的256B真实dataformat，held扫描0x2a为左Shift；48adfa/48af4f的主人/宠UI分支只添加，不反选；434a16场景分支交叉核同但仍依赖完整hover，本项不实现该分支。index9是组8相关按键，不能误称Shift。

当前网页适配：四个明确成员按钮的纯Shift主按钮click添加，左右Shift均支持且说明；Ctrl/Alt/Meta组合或非主按钮拒绝。all按钮、普通点击单选、checkbox、组与快捷键保持。onclick本次sync获取当前完整expected和member，不跨事件保存目标；addMember再sync复核，未选成员通过applyMembers第三次重核并原子sorted union，一次revision/notify；已有成员直接保持mode（包括动态all）/revision/组/说明/偏好，重复不取消。从none添加为single。

addMember(expected,member)接口返回{applied,selection}；expected精确沿T1517完整snapshot，member精确{slot,generation}且必须当前可操作roster。旧选择/entry/身份/代次/缺成员/销毁/失就绪拒绝；无游戏发送、无偏好写。正常页面下一明确命令沿既有选择和业务门，不放宽框选或技能锁。

候选29组选择（原22+新7）、17旧组/实际GameplayUI mocked transport检查通过；候选第一次旧组测试只因隔离目录缺原gameplay-ui依赖失败，保留原日志后补逐字副本通过，不是产品回归。root集成后29/17/14框选纯检查均通过。root正常Chrome选择30条与框选28条通过，sources稳定/errors及blocked均空；新片段使用左右Shift实际按键+正常click、重复幂等/all保留/普通单选零POST。root已看430px正常成员面板；T1539只读51HTTP/219后端/282缓存核同、offline894，未重启。候选和root浏览器结果分别保留。T1530先前真实四成员框选与该新Shift按钮证据分开，不为此次零业务选择重演经济或施法。

证据：[归档说明](../evidence/t1535-shift-member-add/README.md)与逐字SHA映射。低风险纯选择增量按相关检查验收，未重复后端默认全套。
