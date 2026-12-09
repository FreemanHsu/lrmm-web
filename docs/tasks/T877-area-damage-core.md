# T877 · 技能13有限实现

目标与接口：严格遵守CONTRACTS末尾T877–T879、T875研究和T876当前两级配置。共同基线为本任务创建提交；root提供独立worktree。必读CURRENT/CONTRACTS、research/t875-area-damage-scope、对应旧11/12/8实现及测试。已确认两级profile、95逐行伤害、99(0)随机失败、同代6E先于95；未验当前持有/成功失败真实样本/原表现。

独占修改：gateway/area_damage_profiles.py、gateway/area_damage_codec.py、gateway/area_damage_intent.py、tests/unit/test_area_damage_core.py及本任务记录。禁止其它公共文件、实服/API/SQL/Chrome/凭据/进程/共享缓存操作；可读其它实现，不能覆盖root改动。输入原证/已冻契约，输出可审查提交、专项测试命令/结果、限制及必要var归档清单。缺依赖用契约/当前提交而不私造接口；需要改约定先消息root。

完成标准：玩家正常流程所需模块完整，相关失败/旧事件/重复/恢复隔离有有意义专项，已知failed不误恢复。交付仅待root验收，不能称实服完成。停止写入后给提交hash及所有独有产物。
