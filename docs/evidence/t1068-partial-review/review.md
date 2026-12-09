# Partial 续作边界定向复核

修后本范围未见剩余阻断。原 preparation01 report 仍 failed，all_recalls_verified=false，不将已确认一次转换当全部准备完成，也不将新鲜入图活动生命观察称作保存通过。

## 原失败与修复

首次探针复现合法库存timer下降被KeyError('item')拒绝：root读取helper timer结果中不存在的item字段。`probe-01.json`原样保留。root已改从prior完整inventory同group/slot取item核九个TIMERS地址，保持helper输出合同；helper本身仍核物品字段完整不变。修后合法pocket0/940 duration−1通过，其它经济差异仍拒。

## 定向结果

`probe.py`在独占tmp放置原报告副本与明确合成partial-audit，调用当前实际partial_preparation_baseline及RootOwned fresh hook，未替换资产helper。原正确材料、八宠与经济不变的fresh正例通过；允许timer正例通过。下列七反例均拒：report SHA错、audit SHA错、旧receipt unconfirmed、已完成source0再次出现、目的pocket0原record96改变（同时更新hash/alias）、GP+1、库存数量−1。

新增raw_tail_cross_entry_vitals实测记录原尾包0:1/0:2 MP750→新fresh731，均decreased=true，明确observation_not_persistence_verified；不被最后在线731→fresh731的比较掩盖。源pocket0以及其它所有口袋完整record严格保持，已有helper原本容许的自身time原文变化在root口袋门仍被拒绝。

实际根审材料也已只读核验：`actual-material-01.json`证明真实report/audit通过baseline，报告状态failed、confirmed_slots=[0]、all_recalls_verified=false保持。report SHA为4b73e80bc340911aa827550bdd3fe750955a3ea88c0de2c2998f15a0f76c988d；partial audit SHA为4b415c45951a74f1156f6a978c5f599ce9c9c602ff3af8de32cefdbf4738ea67。

preparer静态核对：preparation sequence2须显式--resume-from var/t1068-preparation01，未指定resume的preparation只许sequence1；引用report及root-partial-audit固定路径、实际SHA与前次完全相同offline绑定。route仍走原独立全部准备完成baseline，不能用partial状态代替；root每次非cleanup preparation写前重核partial材料。默认asset observation仍180秒，仅新调用显式3600，上限校验保留。未运行任何preparer main。

## 固定源码及边界

- root SHA256：eafc3db872db0063d05f640a69a57ca90d1d1fc1623b97ef873811bce91d4018
- preparer SHA256：bf3a0bb599b6d69dc4c38c4e9de1e04571d72caa05b3e3d40e94790be306d90c
- quickbar helper SHA256：61adbf0d490d43abe2d73926c29b8d631ac39c123b1e0180e63c57cf3bd94cb7

复现：python3 -B /private/tmp/t1068-partial-review/probe.py。probe-02.json为修后九场景结果，probe-03.json进一步断言正反结果与尾包生命差异。仅离线合成fresh/只读实材料，不构成实服准入已验、真实生命周期保存或运行进程验证。无HTTP/实服/主库写入，原report未修改。
