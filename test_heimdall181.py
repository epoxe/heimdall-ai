import unittest
from unittest.mock import Mock
from PIL import ImageChops
from avatar import PixelAvatar, layers, visual_frame
from avatar_layers import MOUTH_STEPS, MOUTH_BOX, RING_STEPS
from crt_screen import outside_rect

class StabilizedAvatarTests(unittest.TestCase):
    def test_33_mouth_frames_never_change_outside_mouth_mask(self):
        L=layers()
        self.assertEqual(len({L.mouth(i).tobytes() for i in range(MOUTH_STEPS+1)}),33)
        for i in range(MOUTH_STEPS+1):
            diff=ImageChops.difference(L.base,L.mouth(i)).getbbox()
            if diff:
                self.assertGreaterEqual(diff[0],MOUTH_BOX[0])
                self.assertGreaterEqual(diff[1],MOUTH_BOX[1])
                self.assertLessEqual(diff[2],MOUTH_BOX[2])
                self.assertLessEqual(diff[3],MOUTH_BOX[3])
    def test_no_viewport_zoom_or_glitch(self):
        original=visual_frame('idle',256).tobytes()
        for motion in range(12):
            for fault in range(5):
                self.assertEqual(visual_frame('idle',256,motion,fault).tobytes(),original)
    def test_ring_has_independent_cycle_without_changing_face(self):
        L=layers()
        a=L.frame('idle',416,ring_phase=0)
        b=L.frame('idle',416,ring_phase=48)
        self.assertNotEqual(a.tobytes(),b.tobytes())
        self.assertEqual(a.crop((120,55,296,270)).tobytes(),b.crop((120,55,296,270)).tobytes())
        self.assertEqual(a.tobytes(),L.frame('idle',416,ring_phase=RING_STEPS).tobytes())
    def test_pcm_attack_release_and_fixed_camera_with_faults(self):
        factory=Mock(); a=PixelAvatar(Mock(),photo_factory=factory)
        a.render(now=0)
        for i in range(1,15):
            a.render(now=i*.04,speaking=True,level=.9,glitching=True)
            if i==1:self.assertLess(a.mouth_step,MOUTH_STEPS)
        self.assertGreater(a.mouth_step,28)
        a.render(now=.60,speaking=True,level=0)
        self.assertGreater(a.mouth_step,0)
        for i in range(16,40):a.render(now=i*.04,speaking=True,level=0)
        self.assertEqual(a.mouth_step,0)
        a.canvas.create_image.assert_called_once()
    def test_crt_overlay_excludes_fixed_portrait(self):
        rect=(10,20,30,40)
        self.assertEqual(outside_rect([(0,25,45,25,'blue',1)],rect),[(0,25,9,25,'blue',1),(31,25,45,25,'blue',1)])
        self.assertEqual(outside_rect([(15,0,15,45,'blue',1)],rect),[(15,0,15,19,'blue',1),(15,41,15,45,'blue',1)])
