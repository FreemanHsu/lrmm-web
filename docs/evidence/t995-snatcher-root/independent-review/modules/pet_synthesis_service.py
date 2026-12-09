"""One read reservation; closing cannot cancel an unlabelled wire response."""
from copy import deepcopy
from pet_synthesis import parse_synthesis_service, parse_synthesis_result
from pet_summon_session import strict_equal


class PetSynthesisService:
    def __init__(self):
        self.service = self.pending = self.result = None
        self.requests = {}
        self.uncertain = False
        self.revision = 0

    def cached(self, obj):
        cached = self.requests.get(obj['request_id'])
        if cached is not None:
            if not strict_equal(cached['intent'], obj):
                raise ValueError('合成查询编号已用于不同请求')
            return deepcopy(cached['receipt'])

    def request(self, kind, obj, npc, resource):
        if self.pending is not None or self.uncertain or len(self.requests) >= 256:
            raise ValueError('请等待合成服务同步，或重新入图')
        self.revision += 1
        self.result = None
        if kind == 'open':
            self.service = None
        self.pending = dict(kind=kind, request_id=obj['request_id'], npc=npc,
                            resource=resource, mode=1, status='pending', closed=False)
        if kind == 'query':
            self.pending.update(main_slot=obj['main_slot'], sub_slot=obj['sub_slot'],
                main_generation=obj['expected_main']['generation'],
                sub_generation=obj['expected_sub']['generation'],
                service_revision=self.service['revision'])
        receipt = deepcopy(self.pending)
        self.requests[obj['request_id']] = dict(intent=deepcopy(obj), receipt=receipt)
        return deepcopy(receipt)

    def receive(self, body):
        pending = self.pending
        if pending is None:
            return None
        parsed = (parse_synthesis_service(body) if pending['kind'] == 'open'
                  else parse_synthesis_result(body))
        if pending['kind'] == 'open' and parsed['npc'] != pending['npc']:
            raise ValueError('合成服务NPC不匹配')
        self.revision += 1
        if not pending['closed']:
            if pending['kind'] == 'open':
                self.service = dict(service='pet_synthesis', **parsed, resource=pending['resource'],
                    request_id=pending['request_id'], revision=self.revision)
            else:
                self.result = {key: pending[key] for key in ('request_id', 'main_slot',
                    'sub_slot', 'main_generation', 'sub_generation', 'service_revision')}
                self.result.update(parsed)
        receipt = dict(self.requests[pending['request_id']]['receipt'],
                       status='closed' if pending['closed'] else 'received')
        self.requests[pending['request_id']]['receipt'] = receipt
        self.pending = None
        return deepcopy(receipt)

    def close(self):
        self.service = self.result = None
        self.revision += 1
        if self.pending is not None:
            self.pending['closed'] = True

    def expire(self, request_id):
        if self.pending is None or self.pending['request_id'] != request_id:
            return None
        receipt = dict(self.requests[request_id]['receipt'], status='unconfirmed')
        self.requests[request_id]['receipt'] = receipt
        self.pending = None
        self.close()
        self.uncertain = True
        return deepcopy(receipt)

    def view(self):
        return deepcopy(dict(service=self.service, pending=self.pending, result=self.result,
                             uncertain=self.uncertain, revision=self.revision))
