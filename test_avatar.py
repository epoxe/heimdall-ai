import unittest,struct
from avatar import *
from PIL import ImageChops
class AvatarTests(unittest.TestCase):
    def test_bounds(self):
        for i in range(30):
            self.assertTrue(portrait(i%4,i%2,i).size==(N,N))
    def test_mouth_shapes(self):
        frames={portrait(m).tobytes() for m in range(4)}
        self.assertEqual(len(frames),4)
        self.assertEqual([mouth_shape(v) for v in [0,.12,.4,.9]],[0,1,2,3])
    def test_blinks_and_glitches(self):
        self.assertNotEqual(portrait(0,True),portrait(0))
        self.assertEqual(portrait(0,False,8).tobytes(),portrait(0).tobytes())
        self.assertEqual(portrait(0,False,8),portrait(0,False,8))
    def test_photoreal_atlas_frames(self):
        from PIL import Image
        spec=manifest()
        for name,meta in spec['sprites'].items():
            x,y=meta['x'],meta['y'];width=spec['atlas']['cellWidth'];height=spec['atlas']['cellHeight']
            with Image.open(ASSETS/meta['file']) as frame:
                self.assertEqual(frame.convert('RGBA').tobytes(),atlas().crop((x,y,x+width,y+height)).tobytes())
            self.assertEqual(sprite(name).size,(N,N))
        self.assertEqual(len({sprite(name).tobytes() for name in spec['sprites']}),len(spec['sprites']))
        self.assertEqual(artwork().tobytes(),sprite('idle').tobytes())
    def test_pcm_envelope(self):
        self.assertEqual(pcm_level(b''),0)
        self.assertEqual(pcm_level(bytes(2048)),0)
        self.assertEqual(pcm_level(struct.pack('<h',12000)*200),1)
        self.assertGreater(pcm_level(struct.pack('<h',3000)*200),0)
    def test_rendering(self):
        from unittest.mock import Mock
        canvas=Mock()
        factory=Mock()
        avatar=PixelAvatar(canvas,photo_factory=factory)
        avatar.render(now=0)
        canvas.create_image.assert_called_once()
        self.assertEqual(factory.call_count,1)
        avatar.render(now=0);self.assertEqual(factory.call_count,1)
        avatar.render(now=1,speaking=True,level=.9)
        canvas.itemconfigure.assert_called_once()
        self.assertEqual(factory.call_count,2)
    def test_raster_size_and_colors(self):
        im=frame_image(portrait(3))
        self.assertEqual(im.size,(256,256))
        self.assertEqual(im.mode,'RGB')
        self.assertEqual(im.getpixel((0,0)),artwork().getpixel((0,0)))
