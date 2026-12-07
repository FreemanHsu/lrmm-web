# 原恢复探针登录前失败（保留）

source e85084e。root停旧自有scripts/start.sh网关后，其EXIT trap同时关闭四个SSH转发；无监听的直接Probe因此在login阶段六次连接失败，未进入选角。allocation_attempted=false、allocation_sends0、selections=[]，不是单凭发送计数0断言未消费。正常cleanup finaloffline84，close83 complete/roles[]，没有可声称成功的已建立游戏连接。

修复仅运行包装器为Probe单独管理本地回环转发，并让驱动显式支持fresh离线网关last_close=null前态；不放松旧normalclose校验、不改业务或重发已尝试意图。新实际run另目录，原失败报告不覆盖。
