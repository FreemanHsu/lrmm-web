# T1023 有限交付复现

原证及范围见 `../../research/t1023-pet18-presentation.md`。独占输出 `var/t1023-assets/` 四文件，独占日志 `var/t1023-checks/`；root核验或归档前不得删除。没有共享缓存/API/服务或原资料写入。

```sh
python3 -B docs/evidence/t1023-pet18-presentation/probe.py --sources
LRMM_T1023_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' python3 -B tests/unit/test_pet_positive_assets.py -v
python3 -B tools/build_pet_positive_assets.py --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --output var/t1023-assets-rebuilt
node --check var/t1023-assets-rebuilt/pet-positive-assets.js
```

不带显式 `LRMM_T1023_CLIENT_ROOT` 的unit只运行四项归档/限定输出检查，另四原源项明确跳过，不能称八项原源验证。`--output` 必须是新的本checkout var/t1023-*目录，不可覆盖原交付。源SHA全部先核，再验证完整解析和metadata。manifest自身hash及独有产物列表见verification.json。需要重新计算hash时，先确认已读当前文件而非相信历史字段。

首轮unit的两项失败因macOS临时路径 `/var` 是 `/private/var` 别名，被生产的symlink拒绝门正确拦下；测试改用resolve后的真实路径，未放宽生产门。原日志 `var/t1023-checks/unit-initial.log` 保留，最后八项全过见unit-final.log。初探错误另外记录initial-checks.txt。
