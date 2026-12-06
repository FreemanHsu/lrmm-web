"""Reviewed branch coverage, not a replacement for original Lua game rules.

Source: docs/research/npc-dialog.md and t014-npc-deployment/configuration evidence.
The transport/state machinery is generic; only individually evidenced actions
are enabled until economic postconditions for the remaining branches exist.
"""
POLICY={
    281:{'open':'read_only','choices':{},'basis':'NPC_QUEST_281 req1: GetHeroName and menu only'},
    295:{'open':'read_only','choices':{},'basis':'NPC_QUEST_295 req1: literal text only'},
    283:{'open':'read_only','choices':{2:'transition'},'basis':'Existing real 057 to 111 free transfer evidence'},
    # T211 current deployment + T213 original bytecode: req1 reads the name
    # and returns a menu (also writes Lua globals name/req). Req2 grants assets
    # and changes map/revive point; it is NOT an ordinary free transfer.
    383:{'open':'read_only','choices':{},'basis':'T211/T213 NPC_QUEST_383 req1: name and menu only; no asset/task/map effects'},
}
def capabilities():
    return {str(resource):{'open':True,'choices':list(policy['choices'])} for resource,policy in POLICY.items()}
