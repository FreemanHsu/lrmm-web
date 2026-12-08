# T685 · root 双自有账号实例运行隔离准备

基线6a50e29。多人主线需要两个独立自有会话；原LRMM_CONFIG/HTTP_PORT可分离账号和HTTP，但RUNTIME固定var，两个实例会共享日志、创建角色/奖励持久记录和epoch。root有限改动settings.RUNTIME读取LRMM_RUNTIME并解析绝对路径，默认仍root/var；所有既有使用settings.RUNTIME的Bridge/Standalone/奖励目录随实例隔离，不改游戏协议、不复制角色数据。增加config.*.local.json忽略规则，凭据不进入Git。

两项离线检查0.300s通过：两个真实独立Python进程分别使用临时runtime和不同HTTP配置，仅实例化离线StandaloneBridge、写自己的epoch持久记录和事件；socket完全禁止，第二实例不改变第一目录任何字节。另核未设置环境变量时路径/端口/配置默认保持。未登录、未连接两个账号或修改现有var持久状态，不声称多人实服验收。

root后续已拥有的SSH隧道可被两独立本地网关复用，不并行运行两个抢同转发端口的start.sh；具体进程/端口与操作权现场记录。当前第二自有账号未确认：config.local与原bat同一对凭据，已有实测记录只证同一教程账号，已向用户请求另一个本地配置路径或普通注册入口；不推测未知DB账号归属、不改DB创建。多人协议/UI、药品和地图交互继续。
