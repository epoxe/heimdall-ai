"""Offline photo portrait in a 3D Bifröst scene.

The approved Heimdall face, hair, armor and gesture frames are the existing
cinematic portrait cutouts. ModernGL draws the starfield, rotating ring and
prismatic rays behind that portrait. The composite is made at the cinematic
source size and scaled to the Tk canvas. No network, webcam or cloud avatar
service is used. If a graphics context cannot start, the caller keeps the
2D cinematic compositor.
"""
from pathlib import Path
import math
import sys

from PIL import Image
from lip_sync import sample
import bifrost_rays
import cinematic_avatar as cinema

GATE_PERIOD = 24.0
FPS = 30
SCENE = cinema.S
VISEMES = tuple('ABCDEFGH')

VERT = '''
#version 330
in vec2 in_pos;
in vec2 in_uv;
out vec2 v_uv;
void main() {
    v_uv = in_uv;
    gl_Position = vec4(in_pos, 0.0, 1.0);
}
'''
FRAG = '''
#version 330
uniform sampler2D tex;
in vec2 v_uv;
out vec4 f_color;
void main() { f_color = texture(tex, v_uv); }
'''


def asset_root():
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))


def scene_dir():
    return asset_root() / 'heimdall_assets' / 'cinematic'


def portrait_path(name='pose_X.webp'):
    return scene_dir() / name


def viseme_weights(track, now, speaking=False):
    weights = {name: 0.0 for name in VISEMES}
    if not speaking or not track:
        return weights
    cues, start = track
    prev, shape, fraction = sample(cues, now - start)
    if prev in weights:
        weights[prev] = max(0.0, 1.0 - fraction)
    if shape in weights:
        weights[shape] = max(weights[shape], fraction if prev != shape else 1.0)
    return weights


def _quad(corners, uvs):
    """Two triangles. corners and uvs are four (x, y) pairs, image order TL, TR, BL, BR."""
    order = (0, 2, 1, 1, 2, 3)
    data = []
    for index in order:
        data.extend((*corners[index], *uvs[index]))
    return data


def _ndc(x, y, size):
    return (x / size) * 2.0 - 1.0, 1.0 - (y / size) * 2.0


class Avatar3D:
    """Create a standalone GL context or raise; callers then keep the 2D path."""

    def __init__(self):
        import moderngl
        self.moderngl = moderngl
        self.ctx = None
        self.size = None
        self.fbo = None
        self.vbo = None
        self.vao = None
        self.space = None
        self.ring = None
        self._ray_tex = None
        self._ray_key = None
        self._open()

    def _open(self):
        errors = []
        for kwargs in ({'standalone': True}, {'standalone': True, 'require': 330}):
            try:
                self.ctx = self.moderngl.create_context(**kwargs)
                break
            except Exception as exc:
                errors.append(exc)
        if self.ctx is None:
            raise RuntimeError('No standalone 3D context: ' + '; '.join(str(e) for e in errors))
        ring_path = scene_dir() / 'bifrost_ring.png'
        space_path = scene_dir() / 'space.png'
        face_path = portrait_path()
        for path in (ring_path, space_path, face_path):
            if not path.is_file():
                raise FileNotFoundError(path)
        self.prog = self.ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.ctx.enable(self.moderngl.BLEND)
        self.ctx.blend_func = self.moderngl.SRC_ALPHA, self.moderngl.ONE_MINUS_SRC_ALPHA
        self.space = self._texture(Image.open(space_path))
        self.ring = self._texture(Image.open(ring_path))
        self.vbo = self.ctx.buffer(reserve=6 * 4 * 4)
        self.vao = self.ctx.vertex_array(self.prog, [(self.vbo, '2f 2f', 'in_pos', 'in_uv')])

    def _texture(self, image):
        rgba = image.convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        texture = self.ctx.texture(rgba.size, 4, rgba.tobytes())
        texture.filter = (self.moderngl.LINEAR, self.moderngl.LINEAR)
        texture.repeat_x = False
        texture.repeat_y = False
        return texture

    def close(self):
        for item in (self.space, self.ring, self._ray_tex, self.fbo, self.ctx):
            try:
                if item is not None:
                    item.release()
            except Exception:
                pass
        self.space = self.ring = self._ray_tex = self.fbo = self.ctx = None

    def _ensure_target(self, size):
        size = int(size)
        if self.fbo is not None and self.size == size:
            return
        if self.fbo is not None:
            self.fbo.release()
        self.fbo = self.ctx.simple_framebuffer((size, size))
        self.size = size

    def _draw(self, texture, corners, size):
        uvs = ((0.0, 1.0), (1.0, 1.0), (0.0, 0.0), (1.0, 0.0))
        ndc = [_ndc(x, y, size) for x, y in corners]
        packed = _quad(ndc, uvs)
        import numpy as np
        self.vbo.write(np.asarray(packed, np.float32).tobytes())
        texture.use(0)
        self.prog['tex'].value = 0
        self.vao.render(vertices=6)

    def _ring_corners(self, now, size):
        scale = size / float(SCENE)
        ring = 350.0 * scale
        left = 33.0 * scale
        top = -5.0 * scale
        cx = left + ring / 2.0
        cy = top + ring / 2.0
        # Match the cinematic gate: angle advances through a half-turn index,
        # and the texture rotates opposite that index.
        angle = int((now % GATE_PERIOD) / GATE_PERIOD * 720) % 720
        radians = math.radians(angle * 0.5)
        cos_a, sin_a = math.cos(radians), math.sin(radians)
        half = ring / 2.0
        local = ((-half, -half), (half, -half), (-half, half), (half, half))
        corners = []
        for x, y in local:
            # Image y grows downward, so a positive cinematic rotation is clockwise here.
            rx = x * cos_a + y * sin_a
            ry = -x * sin_a + y * cos_a
            corners.append((cx + rx, cy + ry))
        return corners

    def _ray_texture(self, now, size):
        burst = bifrost_rays.phase(now)
        if burst is None:
            return None
        if self._ray_key != (burst, size):
            overlay = bifrost_rays.overlay(*burst).resize((size, size), Image.Resampling.BILINEAR)
            if self._ray_tex is not None:
                self._ray_tex.release()
            self._ray_tex = self._texture(overlay)
            self._ray_key = (burst, size)
        return self._ray_tex

    def render(self, size, now, state='idle', gesture=None, elapsed=0.0, viseme_track=None, speaking=False, pose=None):
        if self.ctx is None:
            self._open()
        size = int(size)
        self._ensure_target(SCENE)
        full = ((0.0, 0.0), (float(SCENE), 0.0), (0.0, float(SCENE)), (float(SCENE), float(SCENE)))
        self.fbo.use()
        self.ctx.clear(0.02, 0.03, 0.06, 1.0)
        self._draw(self.space, full, SCENE)
        rays = self._ray_texture(now, SCENE)
        if rays is not None:
            self._draw(rays, full, SCENE)
        self._draw(self.ring, self._ring_corners(now, SCENE), SCENE)
        raw = self.fbo.read(components=3, alignment=1)
        scene = Image.frombytes('RGB', (SCENE, SCENE), raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM).convert('RGBA')
        name = pose or 'pose_X.webp'
        scene.alpha_composite(cinema.subject(name, SCENE))
        image = scene.convert('RGB')
        if size != SCENE:
            image = image.resize((size, size), Image.Resampling.LANCZOS)
        return image
