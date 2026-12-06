# T017 通用NPC有界协议模块
主agent已复验T014静态工具，原客户端/ZoneServer指纹及A6/A7定位一致。基线de4af93；只做纯协议，不登录/运行服务器/改缓存。必读 docs/research/npc-dialog.md、docs/CONTRACTS.md、gateway/entry.py。
输入输出：新增gateway/npc.py，npc_request(npc,choice=1)->bytes，严格int且非bool，npc0..63、choice1..65535；固定A6+two u16。npc_dialog(body)->dict：4..1000bytes、A7、npc0..63，countu8逐项id16+NUL GB18030(replace)，完整消费无tail；返回{npc,items,text,options}，text为items[0].text或空，options为items[1:]。count0结构合法但UI不代表成功，重复/零ID保留不删、不自动启用。
system_message(body)->dict：F3/id16/argc8+argc*u16，argc0..10且精确长度，返回{message_id,args}；不把F3赋给任何请求或发明文案。
仅修改gateway/npc.py、tests/unit/test_npc.py、docs/tasks/T017-npc-delivery.md。主agent将entry.npc_dialog替换成导入并负责公共状态/UI/政策，禁止你修改entry/standalone/已有测试/总状态。
测试真实历史A7样本兼容，非序号ID256精确保留、两u16大小端、关闭绝不构造choice0、0项/多项、坏长度/尾/缺NUL/截断/非法npc、最大总长、F3 argc0/10/11与坏长度，严格类型；离线无资源缓存。
独立worktree /Users/jun/.codex/worktrees/t017-npc-protocol/lrmm-web，提交指定3文件，测试报告明确仅离线，有限完成即交付待验收。
