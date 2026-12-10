# Insert only this method inside CastOwned; no top-level behavior.
def scope(self,s):
    op=(s.get('world')or{}).get('skill_operation')
    candidate=s
    if isinstance(op,dict) and op.get('kind')=='owner_pet_positive' and op.get('status')=='result_observed':
        proof=getattr(self.assets,'cast',None)
        require(isinstance(proof,dict) and not op.get('prior_session')
            and op.get('epoch')==s['epoch']
            and proof['before']['epoch']==proof['after']['epoch']==s['epoch']
            and proof['before']['entry_generation']==proof['after']['entry_generation']==s['entry_generation']
            and proof['body']['request_id']==op.get('request_id')
            and base.equal(op,proof['receipt']), 'Only current independently proved owner-pet terminal receipt')
        candidate=deepcopy(s);candidate['world']['skill_operation']=None
    return super().scope(candidate)
