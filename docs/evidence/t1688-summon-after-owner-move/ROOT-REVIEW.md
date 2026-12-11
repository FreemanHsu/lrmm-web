# T1688 根集成

生产OwnerPetSession._owner_pet_seed在主人真实75 C≠T时，宠种子取C，保持owner_projection、position_valid=False、deadline=None；原验证器额外要求C==T，导致正常移动后的召唤虽可发送但验证必拒。现仅去除此等式，仍核主人position_valid/noresync/无combat与完整真实seed/SSE投影。未改变网关或页面位置，也未把主人T当宠位置/服务器到达。

调用方必须先提供完整Route023Assets原移动前缀/资产与页面idle，成长段仍拒任何新owner75。根核差分与生产种子机制并顺序集成；29项相关growth检查通过，含3个归档931前像+明确合成召唤的公开检查；其它10有限候选检查另留。原过严守卫的预期拒绝留证。旧静止种子输出保持。

这是验证器兼容修正，没有新实服召唤、攻击、恢复或保存结论；技能/拾取等位置要求不扩展，活动宠生命回退债不改变。
