import unittest,json
from unittest.mock import Mock
from PIL import ImageChops
from cinematic_avatar import P,frame,pose_name,track_pose,subject,background
from bifrost_rays import phase, overlay
from lip_sync import sample,text_cues,validate_cues,energy_aligned
from avatar import PixelAvatar

class CinematicTests(unittest.TestCase):
    def test_all_clips(self):
        from itertools import combinations
        for a,b in combinations('ABCDEFGHX',2):
            for j in range(1,6):
                self.assertTrue((P/f'morph_{a}{b}_{j}.webp').is_file())
    def test_ring_rotates_behind_opaque_subject(self):
        a=frame('pose_X.webp',416,0);b=frame('pose_X.webp',416,3)
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertEqual(a.crop((150,65,265,340)).tobytes(),b.crop((150,65,265,340)).tobytes())
        self.assertEqual(a.tobytes(),frame('pose_X.webp',416,24).tobytes())
    def test_prismatic_bursts_leave_opaque_portrait_unchanged(self):
        for t in (11.8,34.8,60.8,83.8):
            with self.subTest(t=t):
                burst=phase(t)
                angle=int((t%24)/24*720)%720
                self.assertIsNotNone(overlay(*burst).getbbox())
                baseline=background(angle,416).copy()
                baseline.alpha_composite(subject('pose_X.webp',416))
                before=baseline.convert('RGB')
                after=frame('pose_X.webp',416,t)
                diff=ImageChops.difference(before,after)
                self.assertIsNotNone(diff.getbbox())
                opaque=subject('pose_X.webp',416).getchannel('A').point(lambda a:255 if a==255 else 0)
                self.assertIsNone(ImageChops.multiply(diff.convert('L'),opaque).getbbox())
        self.assertIsNone(phase(16))
        self.assertNotEqual(phase(11.8),phase(34.8))
    def test_pose_reverse_and_timing(self):
        self.assertEqual(pose_name('A','B',.25),pose_name('B','A',.75))
        cues=((0,.4,'A'),(.4,.9,'F'),(.9,1.1,'B'))
        self.assertEqual(track_pose((cues,10),10.8),'pose_F.webp')
        self.assertEqual(track_pose((cues,10),12),'pose_X.webp')
        self.assertTrue(track_pose((cues,10),10.44).startswith('morph_'))
    def test_cues(self):
        c=text_cues('Move forward',1.5)
        self.assertGreater(len({x[2] for x in c}),2)
        self.assertAlmostEqual(c[-1][1],1.5)
        self.assertEqual(energy_aligned(bytes(16000),8000,'silence'),((0,1.,'X'),))
        with self.assertRaises(ValueError):validate_cues({'mouthCues':[{'start':0,'end':2,'value':'Z'}]},2)
    def test_actual_player_uses_timed_pose(self):
        a=PixelAvatar(Mock(),photo_factory=Mock(),prefer_3d=False)
        cues=((0,.5,'A'),(.5,1,'D'),(1,1.5,'F'))
        a.render(now=.8,speaking=True,level=.001,viseme_track=(cues,0))
        im=a.photo_factory.call_args.args[0]
        self.assertEqual(im.tobytes(),frame('pose_D.webp',256,.8).tobytes())
        a.render(now=1.3,speaking=True,level=.001,viseme_track=(cues,0))
        self.assertEqual(a.photo_factory.call_args.args[0].tobytes(),frame('pose_F.webp',256,1.3).tobytes())
