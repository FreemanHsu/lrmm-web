# T1009 started_ms 修正定向复验

本次仅读取root工作区修正后的 `gateway/owner_cleanse_session.py`，复制到独占 `results/fixed/owner_cleanse_session.py`。其余源码保持固定 `a68ddf2b`。修正文件未假称提交版本；SHA-256见 `source-hashes`。原失败收据、UI重现、原报告和哈希均未覆盖。

真实 StandaloneBridge 导入该修正文件，预约时钟1000、最终socket写时钟2000。等待write锁期间先送匹配99(1)，不能贡献success或CD；随后释放锁只写一帧，主人MP扣费、匹配99确认，再追加延后原45。

结果：五次public收据 started_ms 均为1000；内部 skill_started_ms=2000，共享CD截至5000。原始99/MP与延后45仍走生产dispatcher。将这些真实收据顺序输入固定版本真实UI：pending正常升级confirmed、busy=false；延后45被追加；同上下文refresh后仍confirmed且不重新锁住。

重现：`PYTHONDONTWRITEBYTECODE=1 python3 results/recheck-fixed.py`、`node results/probe-ui-fixed.js`。证据 `python.json`、`receipts.json`、`ui.json`。后者同时重跑已有生产quickbar/shared gate组合，无新增测试总数宣传。

结论：原报告P1在该指纹修正文件上定向复验通过，未发现补丁时序漏项。可以继续root计划的Chrome I/F1验收；不代表浏览器、真实施放、毒槽解除因果、持久化或原表现已验收。
