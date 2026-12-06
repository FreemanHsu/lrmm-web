# T067 自疗HP已应用/MP与99未应用恢复 · 2026-12-07
主agent已释放唯一实服操作权，代码6c61bad，生产代码同c100530。自有HTTP84068/c100530保持offline，不重启；独立Probe不建监听端口，仅复用既有本地隧道。角色arlen1707最后112/(78,89)，HP39543满，MP最后845/915，八宠30物品T063基线；进入后重新取实时状态，MP至少140。只一次正常自疗给自己，在有效HP BD经真实super应用、MP/成功99尚未观察处关闭本客户端socket并抛异常退出缓冲循环。恢复后旧操作必须保持unconfirmed、HP-only证据和prior_session，无重发；旧epoch拒绝、正常重登资产一致、最终offline。禁止移动/战斗/宠物装备管理/道具消费、共享服务变更。所有子agent无实服权限。

结果PASS：6c61bad独立Probe，初始epoch1 HP39543/MP867（与上次845不同，重新取实时状态）；唯一98，HP已应用时活动intent hp_observed=true/mp_observed=false/success=false，保存cut后abort+异常退出缓冲循环。自动epoch2重入HP39543/MP819，旧意图unconfirmed且prior_session，原HP-only证据未倒填。旧epoch请求拒绝；正常下线epoch3/重登epoch4仍HP39543/MP819、八宠30物品及技能一致；全生命周期98=1，只有69与98非认证zone发送；最终epoch5/offline。原HTTP仍84068/c100530未登录/未重启，独立Probe进程已退出。
MP867→819是恢复前后权威快照，间隔允许自然恢复，不能称此次只耗48MP或从缺99判成功。没有重试、退款或修改服务器；此证据只验HP已应用而MP/99尚未应用的接收边界，不覆盖其它切点、真实拒绝或SQLserial。本阶段保留全部原宠/装备/物品。归档t067-selfheal-partial-*。
