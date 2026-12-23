import unittest
from .checks import audience,channels,group_name,held_page,nav,peers,unique


class Checks(unittest.TestCase):
    def test_dedicated(self):
        for name in ('channelcheck','channelcheck2'):
            self.assertEqual(group_name(name),name)
        for name in ('social','channelcheck1','../channelcheck','channelcheck-1'):
            with self.assertRaises(AssertionError):
                group_name(name)

    def test_remote(self):
        frames=[dict(images=[dict(path='p',x=i,y=5,alpha=1)]) for i in range(4)]
        self.assertEqual(peers(frames,'p')['distinct'],4)
        with self.assertRaises(AssertionError):
            peers(frames,'p',True)
        with self.assertRaises(AssertionError):
            peers(frames[:1]*9,'p')

    def test_permissions(self):
        opts=[['nearby',False],['world',False],['private',False],
              ['team',True],['guild',True],['announcement',True]]
        channels(opts)
        opts[-1][-1]=False
        with self.assertRaises(AssertionError):
            channels(opts)

    def test_delivery(self):
        a=[('nearby','近test'),('world','远test')]
        audience([a,a,a[1:]],'test')
        with self.assertRaises(AssertionError):
            audience([a,a,a],'test')

    def test_page(self):
        row=dict(id='4',channel='private',text='X')
        held_page(dict(messages=[row]),'10','X')
        with self.assertRaises(AssertionError):
            unique([row,row])
        with self.assertRaises(AssertionError):
            held_page(dict(messages=[row]),'4','X')

    def test_nav(self):
        rows=[dict(key=k,hit=True,focus=True) for k in
              ('battle-hud','game-gold','pet-panel','skill-panel','quest-panel')]
        nav(rows)
        rows[3]['hit']=False
        with self.assertRaises(AssertionError):
            nav(rows)

    def test_route_ui(self):
        from types import SimpleNamespace as NS
        from .main import BASE,configure
        primary=NS(ART='same',BASE=BASE,URL=BASE+'/?mode=remake',paths={'login':2})
        second=NS(ART='old',BASE='old',URL='old',paths={})
        r=NS(ui=second,world=NS(ui=second),battle=NS(ui=second))
        configure(r,primary)
        self.assertEqual((second.ART,second.BASE,second.URL),('same',BASE,primary.URL))
        self.assertFalse(second.paths)
        self.assertEqual(primary.paths,{'login':2})
        with self.assertRaises(AssertionError):
            configure(r,second)
