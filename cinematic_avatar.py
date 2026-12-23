"""Three independently composited layers: space, rotating Bifröst, full character.
The facial transition frames are pre-rendered optical-flow morphs; runtime
decodes cached WebP assets and rotates a separate gate texture. No mouth patch,
no full-scene sprite swapping, no image translation or zoom.
"""
from pathlib import Path
from functools import lru_cache
import math,json,sys
from PIL import Image
from lip_sync import sample
import bifrost_rays
P=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))/'heimdall_assets'/'cinematic'
S=416
GATE_PERIOD=24.
FPS=30

@lru_cache(maxsize=96)
def asset(name):
    with Image.open(P/name) as f:return f.convert('RGBA')
@lru_cache(maxsize=1)
def gate():
    return asset('bifrost_ring.png').resize((350,350),Image.Resampling.LANCZOS)

def pose_name(a,b,fraction):
    if a==b or fraction>=.95:return 'pose_'+b+'.webp'
    if fraction<=.05:return 'pose_'+a+'.webp'
    lo,hi=sorted((a,b))
    if a!=lo:fraction=1-fraction
    j=max(1,min(5,round(fraction*6)))
    return f'morph_{lo}{hi}_{j}.webp'

@lru_cache(maxsize=72)
def background(angle,size,burst=None):
    # Quantized 1/2 degree angular phase at 30fps (24s/revolution).
    im=asset('space.png').copy()
    if burst is not None:
        im.alpha_composite(bifrost_rays.overlay(*burst).resize(im.size,Image.Resampling.BILINEAR))
    im.alpha_composite(gate().rotate(-angle*.5,resample=Image.Resampling.BICUBIC),(33,-5))
    if size!=S:im=im.resize((size,size),Image.Resampling.LANCZOS)
    return im

@lru_cache(maxsize=90)
def subject(name,size):
    p=P/name
    if not p.is_file():name='pose_X.webp'
    im=asset(name)
    return im if size==S else im.resize((size,size),Image.Resampling.LANCZOS)

def frame(name,size,now):
    angle=int((now%GATE_PERIOD)/GATE_PERIOD*720)%720
    im=background(angle,size,bifrost_rays.phase(now)).copy()
    im.alpha_composite(subject(name,size))
    return im.convert('RGB')

def track_pose(track,now):
    if not track:return 'pose_X.webp'
    cues,start=track
    a,b,t=sample(cues,now-start)
    return pose_name(a,b,t)
