import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image, ImageChops, ImageStat

from avatar import GESTURES, PixelAvatar
from avatar3d import Avatar3D, asset_root, portrait_path, scene_dir, viseme_weights
from cinematic_avatar import frame


def _mean_diff(left, right):
    diff = ImageChops.difference(left.convert('RGB'), right.convert('RGB'))
    return sum(ImageStat.Stat(diff).mean) / 3.0


class Avatar3DLogicTests(unittest.TestCase):
    def test_photo_portrait_assets_and_license(self):
        master = Path(__file__).resolve().parent / 'heimdall_assets' / 'Heimdall_Master.png'
        with Image.open(master) as image:
            self.assertGreaterEqual(image.size[0], 1024)
            self.assertGreaterEqual(image.size[1], 1024)
        with Image.open(portrait_path()) as pose:
            self.assertEqual(pose.size, (416, 416))
        self.assertTrue((scene_dir() / 'bifrost_ring.png').is_file())
        self.assertTrue((scene_dir() / 'space.png').is_file())
        license_text = (Path(__file__).resolve().parent / 'heimdall_assets' / 'avatar3d' / 'LICENSE.txt').read_text(encoding='utf-8')
        self.assertIn('approved', license_text.lower())
        self.assertIn('No cloud avatar service', license_text)

    def test_asset_root_uses_meipass(self):
        with tempfile.TemporaryDirectory() as raw:
            fake = Path(raw)
            with patch.object(sys, '_MEIPASS', str(fake), create=True):
                self.assertEqual(asset_root(), fake)
                self.assertEqual(portrait_path(), fake / 'heimdall_assets' / 'cinematic' / 'pose_X.webp')
        self.assertTrue(portrait_path().is_file())
        self.assertEqual(asset_root(), Path(__file__).resolve().parent)

    def test_viseme_weights_follow_rhubarb_cues(self):
        idle = viseme_weights(None, 1.0, speaking=True)
        self.assertEqual(sum(idle.values()), 0.0)
        cues = ((0.0, 0.4, 'A'), (0.4, 0.9, 'F'), (0.9, 1.2, 'D'))
        mid_f = viseme_weights((cues, 10.0), 10.8, speaking=True)
        self.assertGreater(mid_f['F'], 0.9)
        self.assertEqual(mid_f['A'], 0.0)
        closed = viseme_weights((cues, 0.0), 0.05, speaking=False)
        self.assertEqual(sum(closed.values()), 0.0)

    def test_failed_3d_start_falls_back_to_2d_frames(self):
        with patch('avatar3d.Avatar3D', side_effect=RuntimeError('no context')):
            avatar = PixelAvatar(Mock(), photo_factory=Mock(), prefer_3d=True)
        self.assertFalse(avatar.mode_3d)
        avatar.render(now=0.8, speaking=True, viseme_track=(((0, 1.5, 'D'),), 0))
        image = avatar.photo_factory.call_args.args[0]
        self.assertEqual(image.tobytes(), frame('pose_D.webp', 256, 0.8).tobytes())

    def test_runtime_3d_failure_switches_to_2d(self):
        avatar = PixelAvatar(Mock(), photo_factory=Mock(), prefer_3d=False)
        avatar.mode_3d = True
        avatar.renderer3d = Mock()
        avatar.renderer3d.render.side_effect = RuntimeError('lost context')
        avatar.render(now=1.0)
        self.assertFalse(avatar.mode_3d)
        image = avatar.photo_factory.call_args.args[0]
        self.assertEqual(image.size, (256, 256))
        self.assertEqual(image.tobytes(), frame('pose_X.webp', 256, 1.0).tobytes())


class Avatar3DRenderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.renderer = Avatar3D()
        except Exception as exc:
            raise unittest.SkipTest(f'3D context unavailable: {exc}')

    @classmethod
    def tearDownClass(cls):
        renderer = getattr(cls, 'renderer', None)
        if renderer is not None:
            renderer.close()

    def test_offscreen_frame_size_and_scene_motion(self):
        idle = self.renderer.render(256, 0.0, state='idle', pose='pose_X.webp')
        later = self.renderer.render(256, 3.0, state='idle', pose='pose_X.webp')
        compact = self.renderer.render(200, 0.0, state='idle', pose='pose_X.webp')
        native = self.renderer.render(416, 0.0, state='idle', pose='pose_X.webp')
        self.assertEqual(idle.size, (256, 256))
        self.assertEqual(idle.mode, 'RGB')
        self.assertEqual(compact.size, (200, 200))
        self.assertEqual(native.size, (416, 416))
        self.assertNotEqual(idle.tobytes(), later.tobytes())

    def test_photo_visemes_gestures_and_rays(self):
        rest = self.renderer.render(416, 0.8, state='speech', speaking=True, pose='pose_X.webp')
        opened = self.renderer.render(416, 0.8, state='speech', speaking=True, pose='pose_D.webp')
        puckered = self.renderer.render(416, 0.8, state='speech', speaking=True, pose='pose_F.webp')
        self.assertNotEqual(rest.tobytes(), opened.tobytes())
        self.assertNotEqual(opened.tobytes(), puckered.tobytes())
        facepalm = self.renderer.render(416, 1.0, state='idle', pose='gesture_facepalm.webp')
        self.assertNotEqual(rest.tobytes(), facepalm.tobytes())
        quiet = self.renderer.render(416, 1.0, state='idle', pose='pose_X.webp')
        burst = self.renderer.render(416, 4.0, state='idle', pose='pose_X.webp')
        self.assertNotEqual(quiet.tobytes(), burst.tobytes())

    def test_live_frame_matches_the_photo_portrait(self):
        rendered = self.renderer.render(416, 0.8, state='idle', pose='pose_X.webp')
        photo = frame('pose_X.webp', 416, 0.8)
        self.assertLess(_mean_diff(rendered, photo), 12.0)
        # The face itself should be the cinematic cutout, not a redrawn bust.
        face = rendered.crop((120, 40, 300, 250))
        reference = photo.crop((120, 40, 300, 250))
        self.assertLess(_mean_diff(face, reference), 6.0)

    def test_pixel_avatar_prefers_photo_scene_when_available(self):
        avatar = PixelAvatar(Mock(), photo_factory=Mock(), prefer_3d=True)
        if not avatar.mode_3d:
            self.skipTest('PixelAvatar could not start 3D')
        avatar.render(now=0.5, speaking=True, viseme_track=(((0.0, 2.0, 'D'),), 0.0))
        image = avatar.photo_factory.call_args.args[0]
        self.assertEqual(image.size, (256, 256))
        self.assertLess(_mean_diff(image, frame('pose_D.webp', 256, 0.5)), 14.0)
        avatar.set_size(200)
        avatar.render(now=0.6)
        self.assertEqual(avatar.photo_factory.call_args.args[0].size, (200, 200))
        self.assertTrue(set(GESTURES))


if __name__ == '__main__':
    unittest.main()
