"""Synthetic traces only. No files, browser, DB or application imports."""
import json
from types import SimpleNamespace
from unittest import TestCase

from .. import report

from .checks import audit, continuous, network_checks, travel


def fixture():
    data=dict(frames=[],events=[],inputs=[],metrics=[])
    log=[]

    def event(phase,at,kind,**kw):
        data['events'].append(dict(phase=phase,at=at,kind=kind,**kw))

    def call(path,status=200):
        log.extend([dict(kind='request',path='/api/'+path,pending=1),
                    dict(kind='response',path='/api/'+path,status=status),
                    dict(kind='end',path='/api/'+path,pending=0)])

    def click(phase,button,start):
        data['inputs'].append(dict(button=button,start=start,ms=31,mode='ready',after='ready',phase=phase))

    call('login')
    call('characters/select',202)
    event('cold',1,'ready')
    event('chase',1000,'phase')
    data['frames'].extend([round(1000+i*1000/60,2),16.67,'chase','transition' if i==0 else 'ready']
                          for i in range(36100))
    for i in range(601):
        t=1000+i*1000
        cell=f'205,{34+i%7}'
        event('chase',t+15,'sample',mode='ready',entry='7',map='050',pets='3',peers='1',peerPets='3',dom=900)
        event('chase',t+20,'position',cell=cell,moving='true')
        click('chase','battle-approach',t+90)
        call('move')
        log.append(dict(kind='approach',species=(41,77)[i%2],goal=[205,34+i%2*6]))
        if i%10==0:
            data['metrics'].append(dict(phase='chase',streams=1,http=0,Documents=1,JSHeapUsedSize=12000+i%3,
                                        Nodes=800,JSEventListeners=314))
    event('warmup',602700,'phase')
    event('travel',604000,'phase')
    for i,dest in enumerate(['066','050']*3):
        t=604000+i*3000
        click('travel','walk-start',t+20)
        call('move')
        event('travel',t+200,'usable',ms=50,map=dest,entry=str(8+i))
        data['frames'].append([t+230,16.67,'travel','ready'])
        log.append(dict(kind='travel',destination=dest))
    event('offline',622000,'phase')
    for _ in range(2):
        log.append(dict(kind='failed',path='/api/events',pending=0))
        call('events')
        call('state')
        log.append(dict(kind='recovered',ms=225,streams=1))
    call('logout')
    return data,log


class TraceAudit(TestCase):
    def test_pair(self):
        data,log=fixture()
        row=audit(data,log,'pair')
        self.assertEqual(row['review'],[])
        self.assertEqual(row['network']['moves'],607)
        self.assertEqual(len(row['network']['recovery']),2)
        self.assertEqual(len(row['travel']['legs']),6)
        self.assertGreater(row['chase']['timing']['longest_ms'],600000)

    def test_blur_between_frames_and_initial_blur(self):
        data,_=fixture()
        data['events'][0]['kind']='unfocused'
        data['events'].insert(2,dict(kind='ready',at=1000.01,phase='chase'))
        data['events'].extend([dict(kind='unfocused',at=300008,phase='chase'),
                               dict(kind='ready',at=300010,phase='chase')])
        flags=set()
        result=continuous(data['frames'],data['events'],flags)
        self.assertLess(result['longest_ms'],305000)
        self.assertIn('chase not ready at entry',flags)

    def test_clock_and_long_gap(self):
        data,_=fixture()
        data['frames'][9000][1]=1500
        flags=set()
        row=continuous(data['frames'],data['events'],flags)
        self.assertLess(row['longest_ms'],600000)
        self.assertIn('frame clock discontinuity',flags)

    def test_population_and_cadence(self):
        data,log=fixture()
        data['inputs'].pop(10)
        data['events']=[r for r in data['events'] if r['kind']!='position']
        next(r for r in log if r['kind']=='approach')['species']=77
        for row in data['metrics']:
            row['http']=1
        issues=audit(data,log,'solo')['review']
        for key in ('sparse movement','approach / ready click count','target alternation',
                    'population, map or entry drift','persistent HTTP in flight'):
            self.assertIn(key,issues)

    def test_focus_generation(self):
        data,_=fixture()
        next(r for r in data['events'] if r['kind']=='usable')['entry']='7'
        data['events'].append(dict(kind='hidden',at=604100,phase='travel'))
        flags=set()
        output=travel(data,'7',flags)
        self.assertTrue(output['legs'][0]['focus_loss'])
        self.assertIn('travel generation',flags)
        self.assertIn('travel focus or missing frames',flags)

    def test_replay_and_subscription(self):
        _,log=fixture()
        slot=next(i for i,r in enumerate(log) if r['kind']=='recovered')
        log[slot:slot]=[dict(kind='request',path='/api/'+p,pending=1) for p in ('events','move','game')]
        flags=set()
        row=network_checks(log,601,flags)
        self.assertEqual([r['subscriptions'] for r in row['recovery']],[2,1])
        self.assertIn('command during recovery',flags)
        self.assertIn('reconnect subscription or state',flags)
        self.assertIn('move count or failure',flags)

    def test_existing_report_passes_unobserved_stationary_chase(self):
        data,log=fixture()
        for row in data['events']:
            if row['kind']=='position':
                row['cell']='205,34' if row['at']<300000 else '205,35'
        files={'samples.jsonl':json.dumps(data),'network.jsonl':'\n'.join(map(json.dumps,log))}

        class InMemory:
            def __truediv__(self,name):
                return SimpleNamespace(read_text=lambda:files[name])

        measured=report.summary(InMemory())
        self.assertFalse(report.assess(measured,'pair',False))
        self.assertIn('sparse movement',audit(data,log,'pair')['review'])
