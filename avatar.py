"""Photo portrait of Heimdall with a 3D Bifröst scene and a 2D fallback.

The animation director runs on the existing Tk refresh loop. The preferred
renderer composites the cinematic portrait frames over an offline 3D ring
scene. If that renderer cannot start, the previous 2D compositor is used.
"""
import json
import math
import random
import struct
import sys
import time
from functools import lru_cache
from pathlib import Path
from PIL import Image, ImageTk
from avatar_layers import MOUTH_STEPS, RING_STEPS, RING_SECONDS
import cinematic_avatar as cinema

N = 256
ASSETS = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent)) / 'heimdall_assets'
GESTURES = {
    'blink': 'Blink', 'scan_left': 'Scan port', 'scan_right': 'Scan starboard',
    'curiosity': 'Curious', 'thinking': 'Thinking', 'disappointed': 'Disappointed',
    'exasperated': 'Exasperated', 'facepalm': 'Facepalm', 'coffee': 'Coffee break',
    'laugh': 'Laugh', 'smirk': 'Skeptical smirk', 'yawn': 'Yawn',
    'instrument_check': 'Instrument check', 'eye_roll': 'Eye roll',
    'sigh': 'Weary sigh', 'wink': 'Wink',
}

@lru_cache(maxsize=1)
def manifest():
    return json.loads((ASSETS/'animations.json').read_text(encoding='utf-8'))

def pcm_level(data):
    total = count = 0
    for (value,) in struct.iter_unpack('<h', data[:len(data)//2*2]):
        total += value*value; count += 1
    return min(1., math.sqrt(total/max(count, 1))/6500)

def loudness_sprite(level):
    for step in reversed(manifest()['audioReactive']['thresholds']):
        if level >= step['min']: return step['sprite']
    return 'idle'

def mouth_shape(level):
    return ('idle','speak_low','speak_medium','speak_high').index(loudness_sprite(level))

@lru_cache(maxsize=1)
def extra_clips():
    return (json.loads((ASSETS/'cinematic'/'extra_clips.json').read_text(encoding='utf-8')) |
            json.loads((ASSETS/'cinematic'/'idle_clips189.json').read_text(encoding='utf-8')))

def clip_spec(name):
    if name in extra_clips():return extra_clips()[name]
    return manifest()['animations'][name]

def duration(name):
    return sum(f['ms'] for f in clip_spec(name)['frames']) / 1000

def animation_sprite(name, elapsed):
    spec = clip_spec(name); frames = spec['frames']
    total = sum(f['ms'] for f in frames)
    ms = max(0, round(elapsed*1000))
    if spec['loop']: ms %= total
    elif ms >= total: return frames[-1]['sprite']
    for f in frames:
        if ms < f['ms']: return f['sprite']
        ms -= f['ms']
    return frames[-1]['sprite']

@lru_cache(maxsize=1)
def atlas():
    with Image.open(ASSETS/manifest()['atlas']['file']) as src:
        return src.convert('RGBA')

@lru_cache(maxsize=96)
def source_sprite(name):
    s = manifest(); meta = s['sprites'][name]; cell = s['atlas']
    x, y = meta['x'], meta['y']
    return atlas().crop((x,y,x+cell['cellWidth'],y+cell['cellHeight'])).convert('RGB')

@lru_cache(maxsize=96)
def sprite(name):
    return source_sprite(name).resize((N,N), Image.Resampling.LANCZOS)

@lru_cache(maxsize=1)
def artwork(): return sprite('idle')

@lru_cache(maxsize=16)
def expression(mouth, blink):
    return sprite('blink_closed' if blink else ('idle','speak_low','speak_medium','speak_high')[mouth])

@lru_cache(maxsize=96)
def styled_sprite(name, glitch=0):
    return visual_frame(name, N, 0, glitch)

def portrait(mouth=0, blink=False, glitch=0):
    name = 'blink_closed' if blink else ('idle','speak_low','speak_medium','speak_high')[max(0,min(3,int(mouth)))]
    return styled_sprite(name,(glitch-1)%4+1 if glitch else 0)

def frame_image(frame,color=None,pixel=1):
    return frame if pixel==1 else frame.resize((N*pixel,N*pixel),Image.Resampling.LANCZOS)

@lru_cache(maxsize=64)
def sized_sprite(name, size):
    return source_sprite(name).resize((size,size), Image.Resampling.LANCZOS)

@lru_cache(maxsize=1)
def layers():
    from avatar_layers import PortraitLayers
    return PortraitLayers(source_sprite)

@lru_cache(maxsize=160)
def visual_frame(name,size,motion=0,glitch=0):
    """Compatibility API: motion/glitch can no longer move the portrait."""
    return layers().frame(name,size)

class IdleDirector:
    """Weighted idle gestures; rare actions have independent cooldowns."""
    COMMON=('blink','scan_left','scan_right','curiosity','thinking','smirk','yawn','instrument_check','eye_roll','sigh','wink')
    WEIGHT=(5,2,2,1.5,1.5,1.5,.65,1.8,1.25,1.1,.9)
    VIKING_WEIGHT=(4,2,2,1.2,1.4,2.4,.4,2.2,2.0,.7,1.4)
    def __init__(self,rng=None):
        self.rng=rng or random.Random(); self.next_at=None; self.coffee_at=None; self.mood_at=None
        self.active=None; self.started=0.; self.last_gesture=None; self.pending=None
        self.weights=self.WEIGHT
    def set_style(self,mode):
        self.weights=self.VIKING_WEIGHT if mode=='Viking' else self.WEIGHT
    def reset(self,now):
        self.active=None; self.pending=None; self.next_at=now+self.rng.uniform(2.6,5.5)
        if self.coffee_at is None:self.coffee_at=now+self.rng.uniform(32,65)
        if self.mood_at is None:self.mood_at=now+self.rng.uniform(14,28)
    def trigger(self,name):
        if name not in GESTURES:raise ValueError('Unknown gesture: '+name)
        self.pending=name
    def _start(self,name,now):
        self.active=name; self.started=now; self.last_gesture=name
        if name=='coffee':self.coffee_at=now+self.rng.uniform(65,125)
        if name in ('disappointed','exasperated','facepalm'):self.mood_at=now+self.rng.uniform(23,52)
    def sample(self,now):
        if self.next_at is None:self.reset(now)
        if self.pending:
            name=self.pending;self.pending=None;self._start(name,now)
        if self.active:
            if now-self.started < duration(self.active):return animation_sprite(self.active,now-self.started)
            self.active=None; self.next_at=now+self.rng.uniform(2.4,6.8)
        if now>=self.next_at:
            if now>=self.coffee_at: name='coffee'
            elif now>=self.mood_at:name=self.rng.choices(('disappointed','exasperated','facepalm'),(5,2,1))[0]
            else:
                choices=[(n,w) for n,w in zip(self.COMMON,self.weights) if n!=self.last_gesture or n=='blink']
                name=self.rng.choices([n for n,w in choices],[w for n,w in choices])[0]
            self._start(name,now)
            return animation_sprite(name,0)
        return 'idle'

class PixelAvatar:
    """Backwards-compatible avatar class. Prefers the photo portrait."""
    def __init__(self,canvas,color=None,pixel=1,photo_factory=None,rng=None,prefer_3d=True):
        self.canvas=canvas;self.size=N*pixel;self.photo_factory=photo_factory or ImageTk.PhotoImage
        self.photo=None;self.item=None;self.last=None;self.photos={}
        self.state=None;self.state_since=0.;self.alerting=False;self.alert_since=0.
        self.current_sprite='idle';self.current_gesture=None;self.director=IdleDirector(rng)
        self.last_level=0.; self.mouth_level=0.; self.mouth_step=0; self.last_render_time=None
        self.mode_3d=False; self.renderer3d=None
        # Load the atlas now so the 2D fallback can paint immediately.
        source_sprite('idle')
        if prefer_3d:
            try:
                from avatar3d import Avatar3D
                self.renderer3d=Avatar3D(); self.mode_3d=True
            except Exception:
                self.renderer3d=None; self.mode_3d=False
    def set_personality(self,mode):
        self.director.set_style(mode)
    def set_size(self,size):
        size=max(128,min(512,int(size)))
        if size!=self.size:
            self.size=size;self.photos.clear();self.last=None
    def preview_gesture(self,name):
        self.director.trigger(name)
    def render(self,speaking=False,level=0,chirping=False,fallback=False,phase=0,now=None,glitching=False,crt=False,crt_seed=0,alert=False,busy=False,listening=False,viseme_track=None,laughing=False):
        now=time.monotonic() if now is None else now
        dt=.04 if self.last_render_time is None else max(0,min(.08,now-self.last_render_time))
        self.last_render_time=now
        if alert and not self.alerting:self.alert_since=now
        self.alerting=bool(alert)
        state='alert' if alert and now-self.alert_since<.9 else 'laugh' if chirping and laughing and not alert else 'chirp' if chirping and not alert else 'speech' if speaking else 'busy' if busy else 'listening' if listening else 'idle'
        if state!=self.state:
            self.state=state; self.state_since=now;self.last_level=0.
            if state=='idle':
                pending=self.director.pending; self.director.reset(now); self.director.pending=pending
            else:self.director.active=None; self.director.pending=None
        elapsed=max(0,now-self.state_since)
        self.current_gesture=None
        if state in ('alert','chirp'):name='alert'
        elif state=='laugh':name=animation_sprite('laugh',elapsed)
        elif state=='speech':
            # A short falloff keeps the status optics from snapping off on every PCM gap.
            self.last_level=max(float(level),self.last_level*.62)
            name=animation_sprite('speaking',elapsed) if fallback else loudness_sprite(self.last_level)
        elif state=='busy':name=animation_sprite('processing',elapsed)
        elif state=='listening':name=animation_sprite('listening',elapsed)
        else:
            name=self.director.sample(now);self.current_gesture=self.director.active
        self.current_sprite=name
        # Keep the legacy status/envelope bookkeeping for UI compatibility;
        # the live portrait no longer uses those old mouth-patch frames.
        target=max(0,min(1,float(level))) if state=='speech' else 0.
        tau=.065 if target>self.mouth_level else .105
        self.mouth_level+=(target-self.mouth_level)*(1-math.exp(-dt/tau))
        if self.mouth_level<.012:self.mouth_level=0.
        self.mouth_step=max(0,min(MOUTH_STEPS,round(self.mouth_level*MOUTH_STEPS)))
        if state=='speech' and viseme_track:
            pose=cinema.track_pose(viseme_track,now)
        elif state=='speech':
            # Silence until actual cues arrive; no volume-controlled flapping.
            pose='pose_X.webp'
        elif state=='chirp':pose='pose_X.webp'
        else:pose='gesture_'+name+'.webp' if name!='idle' else 'pose_X.webp'
        if self.mode_3d:
            gesture_elapsed=max(0.,now-self.director.started) if self.current_gesture else elapsed
            tick=int(now*cinema.FPS)
            key=('3d',self.size,pose,tick,cinema.bifrost_rays.phase(now))
        else:
            angle=int((now%cinema.GATE_PERIOD)/cinema.GATE_PERIOD*720)%720
            key=(pose,angle,cinema.bifrost_rays.phase(now))
        if key==self.last:return
        photo=self.photos.get(key)
        if photo is None:
            frame=None
            if self.mode_3d:
                try:
                    frame=self.renderer3d.render(self.size,now,state=state,gesture=self.current_gesture or ('laugh' if state=='laugh' else None),elapsed=gesture_elapsed if self.mode_3d else elapsed,viseme_track=viseme_track,speaking=state=='speech',pose=pose)
                except Exception:
                    self.mode_3d=False
                    try:self.renderer3d.close()
                    except Exception:pass
                    self.renderer3d=None
                    frame=None
            if frame is None:
                frame=cinema.frame(pose,self.size,now)
            photo=self.photo_factory(frame,master=self.canvas)
            if len(self.photos)>=72:self.photos.pop(next(iter(self.photos)))
            self.photos[key]=photo
        if self.item is None:self.item=self.canvas.create_image(0,0,anchor='nw',image=photo,tags='portrait')
        else:self.canvas.itemconfigure(self.item,image=photo)
        self.photo=photo;self.last=key
