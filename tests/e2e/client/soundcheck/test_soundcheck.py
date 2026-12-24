import json
import unittest
from .main import check_music,check_cues,lab


class TestAudio(unittest.TestCase):
    def test_music(self):
        check_music([[],[]],None,65)
        for volume in [0,64,130]:
            rows=[[dict(src=lab.BASE+'/map-bgm/4.mp3',volume=volume/130,
                   time=t,paused=False,muted=False)] for t in [2,2.25]]
            check_music(rows,4,volume)
            with self.assertRaises(AssertionError):
                check_music(rows,101,volume)
            with self.assertRaises(AssertionError):
                check_music(rows[::-1],4,volume)
            with self.assertRaises(AssertionError):
                check_music([rows[0],rows[1]*2],4,volume)
            with self.assertRaises(AssertionError):
                check_music(rows,None,volume)

    def test_windows(self):
        combat=[dict(request_id='tick-1',result='目标 -8 击败目标')]
        pick=dict(request_id='p',result='拾取 红晶 ×1',version=13)
        cmd={'request_id':'p','action':'pickup'}
        for enabled in (False,True):
            n=int(enabled)
            self.assertEqual(check_cues(combat,n,[pick],n,cmd,pick,enabled),1)
            for rows,hits,picks,tones in [(combat,1-n,[pick],n),(combat,n,[pick],1-n),
                                          (combat+[pick],n,[pick],n),(combat,n,[pick,pick],n),
                                          ([],0,[pick],n)]:
                with self.assertRaises((ValueError,AssertionError)):
                    check_cues(rows,hits,picks,tones,cmd,pick,enabled)

    def test_tracks(self):
        zones=json.loads((lab.ROOT/'server/internal/maps/atlas.json').read_bytes())['zones']
        for key,track,dest in [('057',101,'003'),('003',4,'006'),('006',4,'003'),('003',4,'057')]:
            self.assertEqual(zones[key]['bgm'],track)
            self.assertIn(dest,[row['to'] for row in zones[key]['portals']])

    def test_source_limits(self):
        source=(lab.ROOT/'web/src/world/view.js').read_text()
        # Other scene resources share this branch. Assert both audio actions
        # within that branch without pinning unrelated resource cleanup.
        self.assertRegex(source, r'if\s*\(\s*!retainMusic\s*\)\s*\{[^{}]*'
                                 r'this\.sounds\.clear\(\);\s*this\.sounds\.enabled\.checked\s*=\s*false\b')
        self.assertIn("if(mini.hidden)this.sounds.play('close')",source)
        self.assertIn('this.output.gain.value=Number(volume.value)',source)
        self.assertIn('document.hidden||!this.enabled.checked||!this.output.gain.value',source)
