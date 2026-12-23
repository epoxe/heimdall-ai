"""Offline stylized 3D portrait for the Tk canvas.

ModernGL renders a bust, rotating Bifröst, starfield and prismatic rays into
an offscreen framebuffer. The caller blits the RGB image with the existing
PhotoImage path. No network, webcam or cloud avatar service is used.
"""
from functools import lru_cache
from pathlib import Path
import math
import sys

import numpy as np
from PIL import Image
from lip_sync import sample
import bifrost_rays

GATE_PERIOD = 24.0
FPS = 30
VISEMES = tuple('ABCDEFGH')
SHAPE_INDEX = {name: i for i, name in enumerate(
    ('A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'smile', 'frown', 'laugh', 'yawn', 'smirk'))}

# Part ids must match build_stylized_bust.py
BODY, HEAD, JAW, EYE_L, EYE_R, BROW_L, BROW_R, BEARD, HAIR, RING, CUP, HAND, MOUTH = range(13)
HEAD_PARTS = {HEAD, JAW, EYE_L, EYE_R, BROW_L, BROW_R, BEARD, HAIR, MOUTH}

VERT = '''
#version 330
in vec3 in_pos;
in vec3 in_color;
in vec3 in_normal;
uniform mat4 mvp;
uniform vec3 light_dir;
out vec3 v_color;
void main() {
    gl_Position = mvp * vec4(in_pos, 1.0);
    float ndl = max(0.48, dot(normalize(in_normal), normalize(light_dir)));
    v_color = in_color * ndl;
}
'''
FRAG = '''
#version 330
in vec3 v_color;
out vec4 f_color;
void main() { f_color = vec4(v_color, 1.0); }
'''
STAR_VERT = '''
#version 330
in vec3 in_pos;
in float in_size;
uniform mat4 mvp;
void main() {
    gl_Position = mvp * vec4(in_pos, 1.0);
    gl_PointSize = in_size;
}
'''
STAR_FRAG = '''
#version 330
out vec4 f_color;
void main() {
    vec2 p = gl_PointCoord * 2.0 - 1.0;
    if (dot(p, p) > 1.0) discard;
    f_color = vec4(0.78, 0.88, 1.0, 1.0);
}
'''


def asset_root():
    return Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))


def mesh_path():
    return asset_root() / 'heimdall_assets' / 'avatar3d' / 'heimdall_bust.npz'


def viseme_weights(track, now, speaking=False):
    weights = {name: 0.0 for name in VISEMES}
    if not speaking:
        return weights
    if not track:
        return weights
    cues, start = track
    prev, shape, fraction = sample(cues, now - start)
    if prev in weights:
        weights[prev] = max(0.0, 1.0 - fraction)
    if shape in weights:
        weights[shape] = max(weights[shape], fraction if prev != shape else 1.0)
    return weights


def gesture_pose(state, gesture, elapsed, now, listening=False):
    """Map the existing director states onto stylized head/eye/prop channels."""
    pose = {
        'yaw': 0.0, 'pitch': 0.0, 'roll': 0.0,
        'blink': 0.0, 'wink': 0.0, 'brow': 0.0,
        'smile': 0.0, 'frown': 0.0, 'laugh': 0.0, 'yawn': 0.0, 'smirk': 0.0,
        'cup': 0.0, 'hand': 0.0, 'alert': 0.0,
        'breath': 0.012 * math.sin(now * 1.7),
    }
    cycle = (now * 0.35) % 4.8
    if cycle > 4.55:
        pose['blink'] = min(1.0, (cycle - 4.55) / 0.12) if cycle < 4.67 else max(0.0, 1.0 - (cycle - 4.67) / 0.13)
    if state == 'alert':
        pose.update(alert=1.0, brow=-0.7, pitch=-0.04)
        return pose
    if state == 'listening' or listening:
        pose.update(pitch=-0.03, brow=0.15)
        return pose
    if state == 'busy':
        pose.update(pitch=0.10, yaw=-0.08, brow=0.25)
        return pose
    if state == 'laugh':
        pose.update(laugh=1.0, smile=0.4, pitch=0.06)
        return pose
    if state == 'speech':
        return pose
    name = gesture or 'idle'
    t = max(0.0, elapsed)
    if name == 'blink':
        pose['blink'] = 1.0 if 0.08 <= t <= 0.18 else (0.5 if t < 0.26 else 0.0)
    elif name == 'scan_left':
        pose['yaw'] = -0.38 * _hold(t, 0.25, 0.85, 1.15)
    elif name == 'scan_right':
        pose['yaw'] = 0.38 * _hold(t, 0.25, 0.85, 1.15)
    elif name == 'curiosity':
        pose.update(yaw=0.16, roll=0.12, brow=0.45, pitch=-0.04)
    elif name == 'thinking':
        pose.update(pitch=0.14, yaw=-0.12, brow=0.3)
    elif name == 'disappointed':
        pose.update(frown=1.0, pitch=0.12, brow=-0.2)
    elif name == 'exasperated':
        pose.update(frown=0.6, roll=-0.1, brow=-0.45, pitch=0.04)
    elif name == 'facepalm':
        pose.update(hand=1.0, pitch=0.16, frown=0.7)
    elif name == 'coffee':
        pose['cup'] = _hold(t, 0.8, 2.4, 3.6)
        pose['smile'] = 0.45 if t > 2.2 else 0.0
        pose['pitch'] = 0.08 * pose['cup']
    elif name == 'laugh':
        pose.update(laugh=1.0, smile=0.4, pitch=0.06)
    elif name == 'smirk':
        pose['smirk'] = 1.0
    elif name == 'yawn':
        pose.update(yawn=_hold(t, 0.4, 1.6, 2.8), pitch=0.08, blink=0.35)
    elif name == 'instrument_check':
        pose.update(pitch=0.28, yaw=0.05)
    elif name == 'eye_roll':
        pose.update(pitch=-0.16, brow=0.2, roll=0.08)
    elif name == 'sigh':
        pose.update(pitch=0.1, frown=0.35, blink=0.4)
    elif name == 'wink':
        pose['wink'] = _hold(t, 0.15, 0.45, 0.9)
        pose['smirk'] = 0.4
    return pose


def _hold(t, rise, hold, fall):
    if t <= 0:
        return 0.0
    if t < rise:
        return t / rise
    if t < hold:
        return 1.0
    if t < fall:
        return max(0.0, 1.0 - (t - hold) / max(1e-3, fall - hold))
    return 0.0


def _normals(positions, faces):
    normals = np.zeros_like(positions)
    tris = positions[faces]
    fn = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    for i in range(3):
        np.add.at(normals, faces[:, i], fn)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    lengths[lengths < 1e-8] = 1.0
    return normals / lengths


def _perspective(fovy, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fovy) / 2)
    m = np.zeros((4, 4), np.float32)
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = (2 * far * near) / (near - far)
    m[3, 2] = -1
    return m


def _look_at(eye, target, up):
    eye, target, up = map(lambda v: np.asarray(v, np.float32), (eye, target, up))
    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4, dtype=np.float32)
    m[0, :3] = x
    m[1, :3] = y
    m[2, :3] = z
    m[0, 3] = -np.dot(x, eye)
    m[1, 3] = -np.dot(y, eye)
    m[2, 3] = -np.dot(z, eye)
    return m


def _rotation(yaw, pitch, roll):
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]], np.float32)
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]], np.float32)
    rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]], np.float32)
    return rz @ rx @ ry


@lru_cache(maxsize=1)
def load_mesh():
    path = mesh_path()
    if not path.is_file():
        raise FileNotFoundError(path)
    data = np.load(path)
    return {
        'positions': data['positions'].astype(np.float32),
        'colors': data['colors'].astype(np.float32),
        'faces': data['faces'].astype(np.int32),
        'parts': data['parts'].astype(np.int16),
        'shape_names': [str(n) for n in data['shape_names']],
        'shapes': data['shapes'].astype(np.float32),
    }


class Avatar3D:
    """Create a standalone GL context or raise; callers then keep the 2D path."""

    def __init__(self):
        import moderngl
        self.moderngl = moderngl
        self.mesh = load_mesh()
        self.ctx = None
        self.size = None
        self.fbo = None
        self._stars = None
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
        self.prog = self.ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.star_prog = self.ctx.program(vertex_shader=STAR_VERT, fragment_shader=STAR_FRAG)
        self.ctx.enable(self.moderngl.DEPTH_TEST)
        self.ctx.enable(self.moderngl.PROGRAM_POINT_SIZE)
        rng = np.random.default_rng(7)
        stars = np.zeros((90, 4), np.float32)
        stars[:, 0] = rng.uniform(-2.4, 2.4, 90)
        stars[:, 1] = rng.uniform(-2.4, 2.4, 90)
        stars[:, 2] = rng.uniform(-2.8, -1.4, 90)
        stars[:, 3] = rng.uniform(1.6, 3.4, 90)
        self._stars = stars
        self.star_vbo = self.ctx.buffer(stars.tobytes())
        self.star_vao = self.ctx.vertex_array(self.star_prog, [(self.star_vbo, '3f 1f', 'in_pos', 'in_size')])
        self.vbo = self.ctx.buffer(reserve=self.mesh['positions'].nbytes * 3)
        self.ibo = self.ctx.buffer(self.mesh['faces'].astype('i4').tobytes())
        self.vao = self.ctx.vertex_array(self.prog, [(self.vbo, '3f 3f 3f', 'in_pos', 'in_color', 'in_normal')], self.ibo)
        self.ray_vbo = self.ctx.buffer(reserve=48 * 9 * 4)
        self.ray_vao = self.ctx.vertex_array(self.prog, [(self.ray_vbo, '3f 3f 3f', 'in_pos', 'in_color', 'in_normal')])

    def close(self):
        try:
            if self.ctx is not None:
                self.ctx.release()
        except Exception:
            pass
        self.ctx = None

    def _ensure_target(self, size):
        size = int(size)
        if self.fbo is not None and self.size == size:
            return
        if self.fbo is not None:
            self.fbo.release()
        self.fbo = self.ctx.simple_framebuffer((size, size))
        self.size = size

    def _deformed(self, weights, pose):
        weights = weights or {}
        pos = self.mesh['positions'].copy()
        shapes = self.mesh['shapes']
        names = self.mesh['shape_names']
        for name, amount in weights.items():
            if amount and name in SHAPE_INDEX:
                pos += shapes[SHAPE_INDEX[name]] * float(amount)
        for extra in ('smile', 'frown', 'laugh', 'yawn', 'smirk'):
            amount = pose.get(extra, 0.0)
            if amount and extra in names:
                pos += shapes[names.index(extra)] * float(amount)
        parts = self.mesh['parts']
        rot = _rotation(pose['yaw'], pose['pitch'] + pose['breath'], pose['roll'])
        head = np.isin(parts, list(HEAD_PARTS))
        pivot = np.array([0.0, 0.12, 0.0], np.float32)
        pos[head] = (pos[head] - pivot) @ rot.T + pivot
        blink = max(pose['blink'], 0.0)
        wink = pose['wink']
        for eye, close in ((EYE_L, max(blink, wink)), (EYE_R, blink)):
            if close <= 0:
                continue
            mask = parts == eye
            center = pos[mask].mean(axis=0)
            pos[mask, 1] = center[1] + (pos[mask, 1] - center[1]) * (1.0 - 0.92 * close)
        brow = pose['brow']
        if brow:
            for part, sign in ((BROW_L, -1), (BROW_R, 1)):
                mask = parts == part
                pos[mask, 1] += 0.035 * brow
                pos[mask, 0] += 0.01 * sign * brow
        open_amt = max(weights.get(k, 0.0) for k in ('B', 'C', 'D', 'E', 'H'))
        open_amt = max(open_amt, pose.get('laugh', 0.0), pose.get('yawn', 0.0))
        mouth = parts == MOUTH
        if mouth.any():
            center = pos[mouth].mean(axis=0)
            pos[mouth, 1] = center[1] + (pos[mouth, 1] - center[1]) * (0.35 + 2.4 * open_amt)
            pos[mouth, 0] = center[0] + (pos[mouth, 0] - center[0]) * (0.7 + 0.5 * open_amt)
            if open_amt < 0.08:
                pos[mouth] = (0.0, -8.0, 0.0)
        cup = pose['cup']
        for part in (CUP, HAND):
            mask = parts == part
            pos[mask, 1] += 0.42 * cup
            pos[mask, 2] += 0.10 * cup
            pos[mask, 0] -= 0.18 * cup
        if pose['hand'] and pose['cup'] <= 0:
            mask = parts == HAND
            pos[mask, 1] += 0.62
            pos[mask, 2] += 0.18
            pos[mask, 0] -= 0.36
        hidden = []
        if cup < 0.05 and pose['hand'] < 0.05:
            hidden.extend((CUP, HAND))
        elif cup < 0.05:
            hidden.append(CUP)
        elif pose['hand'] < 0.05:
            hidden.append(HAND)
        for part in hidden:
            pos[parts == part] = (0.0, -8.0, 0.0)
        ring = parts == RING
        angle = (pose.get('ring_angle', 0.0))
        ca, sa = math.cos(angle), math.sin(angle)
        ring_rot = np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]], np.float32)
        ring_pivot = np.array([0.0, 0.10, -0.22], np.float32)
        pos[ring] = (pos[ring] - ring_pivot) @ ring_rot.T + ring_pivot
        return pos, hidden

    def _ray_mesh(self, now):
        burst = bifrost_rays.phase(now)
        if burst is None:
            return None
        index, tick = burst
        verts = []
        age_base = tick / bifrost_rays.FPS
        for beam, angle in enumerate(bifrost_rays.VOLLEYS[index]):
            age = max(0.0, (age_base - beam * 0.11) / (bifrost_rays.DURATION - 0.33))
            if not 0 < age < 1:
                continue
            power = math.sin(math.pi * age) ** 1.25
            reach = 0.42 + 0.38 * min(1.0, age * 5) ** 0.75
            sweep = math.radians(angle + (beam - 1.5) * 4 * age)
            dx, dy = math.cos(sweep), math.sin(sweep)
            px, py = -dy, dx
            z = -0.34
            width = 0.012 + 0.018 * age
            origin = np.array([dx * 0.55, 0.10 + dy * 0.55, z], np.float32)
            tip = origin + np.array([dx * reach, dy * reach, 0.02], np.float32)
            color = np.array(bifrost_rays.SPECTRUM[beam % len(bifrost_rays.SPECTRUM)], np.float32) / 255.0
            color = color * (0.45 + 0.55 * power)
            normal = np.array([0.0, 0.0, 1.0], np.float32)
            corners = [
                origin + np.array([px * width, py * width, 0], np.float32),
                origin - np.array([px * width, py * width, 0], np.float32),
                tip + np.array([px * width * 1.8, py * width * 1.8, 0], np.float32),
                tip - np.array([px * width * 1.8, py * width * 1.8, 0], np.float32),
            ]
            for tri in ((0, 1, 2), (1, 3, 2)):
                for idx in tri:
                    verts.extend((*corners[idx], *color, *normal))
        if not verts:
            return None
        return np.asarray(verts, np.float32)

    def render(self, size, now, state='idle', gesture=None, elapsed=0.0, viseme_track=None, speaking=False):
        if self.ctx is None:
            self._open()
        self._ensure_target(size)
        pose = gesture_pose(state, gesture, elapsed, now, listening=state == 'listening')
        pose['ring_angle'] = -((now % GATE_PERIOD) / GATE_PERIOD) * math.tau
        weights = viseme_weights(viseme_track, now, speaking=speaking and state == 'speech')
        positions, _hidden = self._deformed(weights, pose)
        normals = _normals(positions, self.mesh['faces'])
        packed = np.hstack((positions, self.mesh['colors'], normals)).astype(np.float32)
        self.vbo.write(packed.tobytes())
        proj = _perspective(32.0, 1.0, 0.1, 12.0)
        view = _look_at((0.0, 0.02, 3.15), (0.0, -0.04, 0.0), (0.0, 1.0, 0.0))
        mvp = (proj @ view).T.astype(np.float32)
        self.fbo.use()
        self.ctx.clear(0.03, 0.08, 0.14, 1.0)
        self.star_prog['mvp'].write(mvp.tobytes())
        self.star_vao.render(self.moderngl.POINTS)
        self.prog['mvp'].write(mvp.tobytes())
        self.prog['light_dir'].value = (0.25, 0.45, 0.95)
        self.vao.render()
        rays = self._ray_mesh(now)
        if rays is not None:
            self.ray_vbo.write(rays.tobytes())
            self.ray_vao.render(vertices=len(rays) // 9)
        raw = self.fbo.read(components=3, alignment=1)
        image = Image.frombytes('RGB', (self.size, self.size), raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        return image
