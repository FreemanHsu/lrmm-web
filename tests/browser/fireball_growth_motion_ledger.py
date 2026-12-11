"""T1620 proof composition only: no transport, actions, auth or asset acceptance.
Preserves immutable accepted snapshot/RX/SSE boundaries. Root registers ACTUAL
HTTP results once; prewrite checks are observations, never reservations here.
"""
from copy import deepcopy
import hashlib,json,importlib.util
from pathlib import Path
import fireball_growth_motion as motion
require,equal=motion.require,motion.equal
STAGES={'fresh','before_summon','summon_prewrite','summon','before_attack','attack_prewrite',
        'attack_observation','settled','recall_eligibility','before_recall','recall_prewrite','recall','complete'}
PATHS={'summon':'/api/pets/summon','attack':'/api/attack','recall':'/api/pets/recall'}
EXTRA=('tests/browser/fireball_growth_motion_ledger.py','tests/browser/fireball_growth_motion.py',*motion.EXTRA)
def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False,separators=(',',':')).encode()).hexdigest()
def event_prefix(state,events):
    require(type(events)is list,'Full bounded safe event list')
    return deepcopy([e for e in events if e.get('epoch')==state['epoch'] and e.get('id',0)<=state['last_event_id']])

def _recall_source(p):
    """Closed recovery scope, not a battle health policy or save proof."""
    stats=p.get('stats')
    return (type(stats)is list and len(stats)==14 and all(type(v)is int and 0<=v<=65535 for v in stats)
        and all(type(p.get(k))is int for k in ('resource','variant','level','storage','slot','hp','max_hp'))
        and (p['resource'],p['variant'],p['storage'],p['slot'])==(208,0,0,0)
        and 20<=p['level']<=22 and p.get('stats_current')is True
        and 0<p['hp']==stats[10]<=p['max_hp']==stats[12] and 0<=stats[11]<=stats[13])


class MotionLedger:
    def __init__(self,fresh,rows,events,*,prepared_active=False,map_id='003',recall_only=False,recovery_only=False):
        require(type(prepared_active)is bool,"Explicit prepared_active boolean")
        require(type(map_id)is str and map_id in ('003','023'),'Explicit supported ledger map')
        require(type(recall_only)is bool and (not recall_only or prepared_active is True and map_id=='023'),'Recall-only requires prepared023')
        self.recall_only=recall_only
        require(type(recovery_only)is bool and (not recovery_only or map_id=='023' and prepared_active is False and recall_only is False),'Recovery-only requires six-pocket023')
        self.recovery_only=recovery_only
        self.map_id=map_id
        self.prepared_active=prepared_active
        if prepared_active:
            pets=fresh["world"]["pets"];p=pets.get("0:0",{})
            require(set(pets)=={"0:0","1:0","1:2","1:3","1:4","1:5"} and p.get("resource")==208 and p.get("variant")==0 and (_recall_source(p) if recall_only else p.get("level")==20 and p.get("hp")==182 and p.get("stats",[])[11:12]==[58]),"Prepared six-pet active208 layout")
        if recall_only:
            require(_recall_source(p),'Fixed living208 recall-only source')
        proof=motion.motion_proof(fresh,fresh,rows,events,phase='idle',map_id=self.map_id)
        self.initial=deepcopy(fresh)
        key=digest(fresh);self._nodes={key:deepcopy(fresh)};self._chain=[key];self._edges=[]
        self._raw=deepcopy(motion.snapshot_rx_prefix(fresh,rows));self._events=event_prefix(fresh,events)
        self._registered={};self._observed=set();self.initial_proof=deepcopy(proof)

    @property
    def checkpoint_chain(self):
        """Detached motion-only predecessor certificates; never asset acceptance."""
        return deepcopy(getattr(self, '_checkpoint_chain', []))

    @property
    def checkpoint_proof(self):
        chain=self.checkpoint_chain
        return chain[-1] if chain else None

    @classmethod
    def from_checkpoint(cls,previous,fresh,rows,events):
        """New one-transaction ledger at an already accepted recall boundary.

        Later snapshots must first pass previous.check('complete', ...), with
        the caller's full asset guard. No implicit edge, entry or counter reset.
        """
        require(isinstance(previous,cls),'Actual previous motion ledger required')
        require(not previous.recall_only and not previous.recovery_only,'Recovery/recall-only cannot create a growth checkpoint')
        require('recall' in previous._registered and 'recall' in previous._observed,
                'Checkpoint requires registered and observed original recall')
        old=previous.previous
        require(previous.map_id in ('003','023') and fresh['world']['map']==previous.initial['world']['map']==previous.map_id,
                'Checkpoint cannot change the bound map')
        require(all(equal(fresh[k],previous.initial[k]) for k in ('epoch','entry_generation','retry')),
                'Checkpoint must retain original epoch/entry/retry')
        require(equal(fresh,old),'Checkpoint requires latest exact accepted full boundary')
        require(set(fresh['world']['pets'])=={f'1:{i}' for i in range(6)}
                and all(p['storage']==1 and p['slot']==i for i in range(6)
                        for p in [fresh['world']['pets'][f'1:{i}']]),
                'Checkpoint requires six pockets and no active pet')
        require(equal(motion.snapshot_rx_prefix(old,rows),previous._raw),
                'Checkpoint original RX prefix changed or truncated')
        require(equal(event_prefix(old,events),previous._events),
                'Checkpoint original SSE prefix changed or truncated')
        chain=previous._chain;edges=previous._edges
        require(len(chain)==len(edges)+1 and len(set(chain))==len(chain)
                and chain[0]==digest(previous.initial) and chain[-1]==digest(old),
                'Complete original motion chain required')
        require(all(digest(previous._nodes[k])==k for k in chain),
                'Original accepted snapshot digest changed')
        for i,edge in enumerate(edges):
            require(edge['from_sha256']==chain[i] and edge['to_sha256']==chain[i+1]
                    and edge['proof']['full_motion_verified'] is True,
                    'Connected accepted predecessor motion edges required')
        recall=previous._registered['recall']
        recall_edges=[e for e in edges if e['phase']=='recall']
        require(len(recall_edges)==1 and recall['http_status']==200
                and recall['path']==PATHS['recall'],
                'One original registered recall edge required')
        edge=recall_edges[0]
        require(edge['proof_before_sha256']==digest(recall['before'])
                and equal(edge['actual_http'],{k:recall[k] for k in ('path','body','reply','http_status')}),
                'Recall edge must bind original actual HTTP')
        proof=motion.motion_proof(recall['before'],previous._nodes[edge['to_sha256']],
                                  rows,events,recall['body'],recall['reply'],phase='recall',map_id=previous.map_id)
        require(equal(proof,edge['proof']),'Original recall motion proof changed')
        # Constructor proves the exact boundary without changing raw or counts.
        current=cls(fresh,rows,events,prepared_active=False,map_id=previous.map_id)
        predecessors=previous.checkpoint_chain
        for i,certificate in enumerate(predecessors):
            payload={k:v for k,v in certificate.items() if k!='sha256'}
            require(certificate['sha256']==digest(payload)
                    and certificate['parent_sha256']==(predecessors[i-1]['sha256'] if i else None),
                    'Original predecessor digest chain changed')
        certificate=dict(schema_version=1,scope='same_entry_motion_only',
            parent_sha256=predecessors[-1]['sha256'] if predecessors else None,
            context={k:fresh[k] for k in ('epoch','entry_generation','retry')},
            previous_initial_sha256=digest(previous.initial),
            boundary_sha256=digest(fresh),
            previous_ledger_sha256=digest(dict(chain=chain,edges=edges,
                registered=previous._registered,observed=sorted(previous._observed),
                raw=previous._raw,events=previous._events)),
            recall_sha256=digest(recall),raw_prefix_sha256=digest(previous._raw),
            event_prefix_sha256=digest(previous._events),
            full_motion_verified=True,full_assets_verified=False,
            server_arrival_verified=False,persistence_verified=False)
        certificate['sha256']=digest(certificate)
        current._checkpoint_chain=deepcopy([*predecessors,certificate])
        return current

    @property
    def previous(self):return deepcopy(self._nodes[self._chain[-1]])

    def register(self,phase,before,body,reply,*,http_status):
        """Register one actual completed HTTP exchange, after root prewrite proof.
        No registration before response, retries, overwrites or inferred replies.
        `before` must be latest fully checked dispatch boundary. Request shape
        and real reply are revalidated by original phase proof, not trusted here.
        """
        require(not self.recovery_only or phase in ('summon','recall'),'Recovery-only forbids attack registration')
        require(not self.recall_only or phase=='recall','Recall-only rejects non-recall registration')
        require(phase in PATHS and phase not in self._registered,'One actual HTTP exchange per phase')
        require(not self.prepared_active or phase!='summon','Prepared active cannot register summon')
        require(type(http_status)is int and http_status==200,'Actual HTTP200 required')
        key=digest(before)
        require(key==self._chain[-1] and equal(before,self._nodes[key]),'Register needs latest fully checked actual dispatch boundary')
        require(type(body)is dict and type(body.get('epoch'))is int and body['epoch']==self.initial['epoch'] and type(reply)is dict,'Current original body and reply')
        require('recall'not in self._registered,'No write after recall registration')
        if phase=='summon':require(not self._registered,'Summon is first and unique')
        else:require(self.prepared_active or 'summon'in self._observed,'Actual summon proof before later business')
        if phase=='attack':require('attack'not in self._registered,'No repeated attack')
        if phase=='recall':require('attack'not in self._registered or 'attack'in self._observed,'No recall before original attack motion proof')
        record=dict(phase=phase,path=PATHS[phase],before=deepcopy(before),body=deepcopy(body),reply=deepcopy(reply),http_status=http_status)
        self._registered[phase]=record
        return dict(phase=phase,path=PATHS[phase],before_sha256=key,http_status=http_status,motion_verified=False)

    def _stage(self,stage,body):
        require(stage in STAGES,'Closed growth callback stage')
        require(not self.recovery_only or stage not in ('before_attack','attack_prewrite','attack_observation','settled'),'Recovery-only forbids attack or settlement')
        require(not self.recall_only or stage in ('fresh','recall_eligibility','before_recall','recall_prewrite','recall','complete'),'Recall-only rejects non-recall stage')
        require(not self.prepared_active or stage not in('before_summon','summon_prewrite','summon'),'Prepared active cannot prove summon')
        if stage in ('fresh','before_summon','summon_prewrite'):
            require(not self._registered,'No repeated initial stage after actual write')
        elif stage in ('before_attack','attack_prewrite'):
            require((self.prepared_active or 'summon'in self._observed) and 'attack'not in self._registered and 'recall'not in self._registered,'Unspent attack prewrite only')
        elif stage in ('recall_eligibility','before_recall','recall_prewrite'):
            require((self.prepared_active or 'summon'in self._observed) and 'recall'not in self._registered,'Unspent recall eligibility only')
        elif stage=='complete':require('recall'in self._observed,'Completion requires original recall proof')
        else:
            phase={'summon':'summon','attack_observation':'attack','settled':'attack','recall':'recall'}[stage]
            require(phase in self._registered and equal(body,self._registered[phase]['body']),'Result requires exact registered actual body')
            if phase=='attack':require('recall'not in self._registered,'No attack proof after recall')
            if phase=='summon':require('attack'not in self._registered and 'recall'not in self._registered,'No old summon result after later business')

    def check(self,stage,before,after,body,rows,events):
        """GrowthAssets callback. All mutations publish only after proof succeeds.
        Long input intervals return a connected chain of stored exact boundaries.
        An attack extension is proved from its SAME registered anchor to both the
        accepted previous boundary and new endpoint; it is never relabeled idle.
        """
        self._stage(stage,body)
        initial=self.initial;previous=self.previous;previous_key=self._chain[-1]
        for s in (before,after):
            require(s['world']['map']==initial['world']['map']==self.map_id,'Same bound ledger map')
            require(all(equal(s[k],initial[k]) for k in ('epoch','entry_generation','retry')),'Same original ledger context')
            require(motion.clock(s['bridge_ms']) and 0<=s['bridge_ms']-initial['bridge_ms']<=600000,'Original bounded ledger clock')
        require(after['bridge_ms']>=previous['bridge_ms'] and after['last_event_id']>=previous['last_event_id'],'No boundary rollback')
        require(equal(motion.snapshot_rx_prefix(previous,rows),self._raw),'Accepted original RX prefix changed')
        require(equal(event_prefix(previous,events),self._events),'Accepted safe SSE prefix changed')
        before_key=digest(before);after_key=digest(after)
        # Self-boundary requests can be accepted by a real previous->after proof
        # in THIS call. Arbitrary intermediate/old unproved snapshots cannot.
        require(before_key in self._nodes or equal(before,after),'Input before must be an exact accepted boundary or the new self-boundary')
        phase='idle';record=None
        if 'recall'in self._registered and 'recall'not in self._observed:phase='recall'
        elif 'recall'not in self._registered and 'attack'in self._registered:phase='attack'
        elif 'summon'in self._registered and 'summon'not in self._observed:phase='summon'
        prefix_proof=None
        if phase!='idle':
            record=self._registered[phase];anchor=record['before'];anchor_key=digest(anchor)
            require(anchor_key in self._chain,'Registered anchor must remain an accepted chain node')
            if not equal(anchor,previous):
                require(phase=='attack' and phase in self._observed,'Only the same observed attack may extend cumulatively')
                prefix_proof=motion.motion_proof(anchor,previous,rows,events,record['body'],record['reply'],phase=phase,map_id=self.map_id)
            proof=motion.motion_proof(anchor,after,rows,events,record['body'],record['reply'],phase=phase,map_id=self.map_id)
        else:
            anchor=previous;anchor_key=previous_key
            proof=motion.motion_proof(previous,after,rows,events,phase='idle',map_id=self.map_id)
        edge=dict(from_sha256=previous_key,to_sha256=after_key,
            from_ms=previous['bridge_ms'],to_ms=after['bridge_ms'],phase=phase,
            proof_before_sha256=anchor_key,proof=deepcopy(proof),accepted_prefix_proof=deepcopy(prefix_proof))
        if record is not None:
            edge['actual_http']=dict(path=record['path'],body=deepcopy(record['body']),reply=deepcopy(record['reply']),http_status=record['http_status'])
        chain=list(self._chain);edges=deepcopy(self._edges)
        if after_key!=previous_key:
            require(after_key not in self._nodes,'Cannot revisit earlier full boundary')
            chain.append(after_key);edges.append(edge)
        require(before_key in chain,'New before was not proved')
        start=chain.index(before_key);end=chain.index(after_key)
        require(start<=end,'Requested span reversed')
        covered=edges[start:end]
        cursor=before_key
        for part in covered:
            require(part['from_sha256']==cursor and part['proof']['full_motion_verified']is True,'Connected actual proof chain required')
            cursor=part['to_sha256']
        require(cursor==after_key,'Proof chain does not cover requested endpoints')
        result=dict(epoch=initial['epoch'],before_ms=before['bridge_ms'],after_ms=after['bridge_ms'],
            full_motion_verified=True,stage=stage,before_sha256=before_key,after_sha256=after_key,
            chain=covered,boundary_check=edge,latest=deepcopy(after['latest']),
            owner_motion_eligibility=deepcopy(after['world']['owner_motion_eligibility']),
            server_arrival_verified=False,persistence_verified=False,full_assets_verified=False)
        # Callback is intended to be the LAST validating step of GrowthAssets.
        # Caller must stop if subsequent non-motion checks reject; this ledger
        # never asserts full assets accepted merely because its motion is valid.
        self._nodes[after_key]=deepcopy(after);self._chain=chain;self._edges=edges
        self._raw=deepcopy(motion.snapshot_rx_prefix(after,rows));self._events=event_prefix(after,events)
        if phase!='idle':self._observed.add(phase)
        return deepcopy(result)

    __call__=check
