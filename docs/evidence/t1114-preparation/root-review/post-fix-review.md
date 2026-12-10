# T1118 修后有限复验

root已修原报告指出的lease真类型缺口：slot与before_offline_epoch真int，离线predecessor逐字段strict_equal，last_close严格结构相等。修后12项新派发探针仍通过；直接执行实际AST条件，合法lease/前像通过，slot2.0、before_offline_epoch浮点、last_close.epoch浮点均拒绝。此范围无剩余阻碍。原review.md/probe-01.log/SHA256.json保留，lease-types.patch仅历史候选，不应再应用。

命令：PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1118-root-envelope-review/probe-fixed.py

最新完整输出probe-04-fixed.log。probe-03-fixed.log原失败保留：探针误将含浮点运行投影的online fixture用于offline predecessor门；已改为精确offline/null世界，未修改产品；只读实际根封装，纯内存依赖，未prepare/execute、未调用任何HTTP/浏览器/服务/真实lease。真实部署/操作仍仅root负责。
