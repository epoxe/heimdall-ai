"""Original offline HEIMDALL sound design; legacy module name for compatibility."""
import random
import struct
import sys,wave
from pathlib import Path
from functools import lru_cache
from neural_voice import volume_scale

SOUNDS={'received':'B3 Dark Computer','laugh':'R5 Sinister Heavy Laugh'}
RETIRED_CUES=frozenset(('idle','success','beep','combat','fault','sigh','whisper','gong','open','close','alert'))
CLIPS={'received':'B3_Dark_Computer.wav','laugh':'R5_Sinister_Heavy_Laugh.wav'}

@lru_cache(maxsize=8)
def clip_samples(kind,rate):
    root=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
    with wave.open(str(root/'Sound_Previews'/CLIPS[kind]),'rb') as f:
        if f.getnchannels()!=1 or f.getsampwidth()!=2:raise ValueError('Expected mono 16-bit effect')
        original_rate=f.getframerate()
        raw=f.readframes(f.getnframes())
    src=struct.unpack('<%dh'%(len(raw)//2),raw)
    if original_rate==rate:return src
    count=max(2,round(len(src)*rate/original_rate))
    ratio=original_rate/rate
    out=[]
    for i in range(count):
        pos=min(i*ratio,len(src)-1)
        lo=int(pos);hi=min(lo+1,len(src)-1)
        out.append(round(src[lo]+(src[hi]-src[lo])*(pos-lo)))
    return tuple(out)

class LaughClock:
    def __init__(self,rng=None):
        self.rng=rng or random.Random()
        self.last=-1e9
    def poll(self,now,humorous,ready,enabled=True):
        if not (enabled and humorous and ready) or now-self.last<90:return False
        if self.rng.random()>=.35:return False
        self.last=now;return True

HUMOR_MARKER='[[HEIMDALL_HUMOR]]'
def split_humor(text):
    marked=text.rstrip().endswith(HUMOR_MARKER)
    return text.replace(HUMOR_MARKER,'').strip(),marked

def synthesize_sound(kind,rate=44100,volume=1.,rng=None):
    """Only the two selected audio clips are available."""
    if kind in RETIRED_CUES:return b''
    if kind not in SOUNDS:raise ValueError('Unknown sound effect')
    samples=clip_samples(kind,rate)
    scale=volume_scale(volume)
    out=[round(v*scale) for v in samples]
    out[0]=out[-1]=0
    return struct.pack('<%dh'%len(out),*out)

def synthesize_chirp(rate=44100,volume=1.,rng=None,acknowledgment=False):
    """Compatibility entry point: No ambient sound; only the selected acknowledgment."""
    return synthesize_sound('received' if acknowledgment else 'idle',rate,volume,rng)

def play_chirp(volume,acknowledgment=False,*,kind=None,stop=None):
    kind=kind or ("received" if acknowledgment else "idle")
    if kind not in SOUNDS or volume<=0:return
    import sounddevice as sd
    output=sd.query_devices(kind='output')
    rate=int(output['default_samplerate'])
    data=synthesize_sound(kind or ('received' if acknowledgment else 'idle'),rate,volume)
    if stop and stop():return
    # Chunked playback yields promptly to priority warnings.
    with sd.RawOutputStream(samplerate=rate,channels=1,dtype='int16',latency='low') as stream:
        chunk=max(2,int(rate*.02)*2)
        for i in range(0,len(data),chunk):
            if stop and stop():stream.abort();return
            stream.write(data[i:i+chunk])
