import sys, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock, patch

from avatar import GESTURES, PixelAvatar
from avatar3d import (
    Avatar3D, asset_root, gesture_pose, load_mesh, mesh_path, viseme_weights,
)
from cinematic_avatar import frame


class Avatar3DLogicTests(unittest.TestCase):
    def test_mesh_license_and_blendshapes(self):
        mesh = load_mesh()
        self.assertGreater(len(mesh['positions']), 500)
        self.assertEqual(mesh['positions'].shape[1], 3)
        self.assertEqual(set(mesh['shape_names'][:8]), set('ABCDEFGH'))
        license_text = (mesh_path().parent / 'LICENSE.txt').read_text(encoding='utf-8')
        self.assertIn('original work', license_text.lower())
        self.assertIn('No cloud avatar service', license_text)

    def test_asset_root_uses_meipass(self):
        with tempfile.TemporaryDirectory() as raw:
            fake = Path(raw)
            with patch.object(sys, '_MEIPASS', str(fake), create=True):
                self.assertEqual(asset_root(), fake)
                self.assertEqual(mesh_path(), fake / 'heimdall_assets' / 'avatar3d' / 'heimdall_bust.npz')
        self.assertTrue(mesh_path().is_file())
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

    def test_every_director_gesture_has_a_3d_pose(self):
        rest = gesture_pose('idle', None, 0.0, 1.0)
        changed = []
        sample_at = {'blink': 0.12}
        for name in GESTURES:
            pose = gesture_pose('idle', name, sample_at.get(name, 0.4), 1.0)
            if pose != rest:
                changed.append(name)
        self.assertEqual(set(changed), set(GESTURES))
        self.assertGreater(gesture_pose('alert', None, 0.1, 1.0)['alert'], 0)
        self.assertNotEqual(gesture_pose('busy', None, 0.2, 1.0)['pitch'], rest['pitch'])
        self.assertNotEqual(gesture_pose('listening', None, 0.2, 1.0)['brow'], rest['brow'])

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
        idle = self.renderer.render(256, 0.0, state='idle')
        later = self.renderer.render(256, 3.0, state='idle')
        compact = self.renderer.render(200, 0.0, state='idle')
        self.assertEqual(idle.size, (256, 256))
        self.assertEqual(idle.mode, 'RGB')
        self.assertEqual(compact.size, (200, 200))
        self.assertNotEqual(idle.tobytes(), later.tobytes())

    def test_visemes_and_rays_change_the_bust(self):
        rest = self.renderer.render(256, 0.8, state='speech', speaking=True)
        opened = self.renderer.render(256, 0.8, state='speech', speaking=True,
                                      viseme_track=(((0.0, 2.0, 'D'),), 0.0))
        puckered = self.renderer.render(256, 0.8, state='speech', speaking=True,
                                        viseme_track=(((0.0, 2.0, 'F'),), 0.0))
        self.assertNotEqual(rest.tobytes(), opened.tobytes())
        self.assertNotEqual(opened.tobytes(), puckered.tobytes())
        quiet = self.renderer.render(256, 1.0, state='idle')
        burst = self.renderer.render(256, 4.0, state='idle')
        self.assertNotEqual(quiet.tobytes(), burst.tobytes())

    def test_pixel_avatar_prefers_3d_when_available(self):
        avatar = PixelAvatar(Mock(), photo_factory=Mock(), prefer_3d=True)
        if not avatar.mode_3d:
            self.skipTest('PixelAvatar could not start 3D')
        avatar.render(now=0.5, speaking=True, viseme_track=(((0.0, 2.0, 'D'),), 0.0))
        image = avatar.photo_factory.call_args.args[0]
        self.assertEqual(image.size, (256, 256))
        self.assertNotEqual(image.tobytes(), frame('pose_D.webp', 256, 0.5).tobytes())
        avatar.set_size(200)
        avatar.render(now=0.6)
        self.assertEqual(avatar.photo_factory.call_args.args[0].size, (200, 200))


if __name__ == '__main__':
    unittest.main()
