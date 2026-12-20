"""Local phoneme cue extraction for already-synthesized speech.
Rhubarb's fast phonetic recognizer runs in a bounded subprocess before playback.
No upload, network or new voice-engine dependency. Critical alerts skip it.
"""
import math, json, os, re, subprocess, tempfile, wave, struct, sys, time
from pathlib import Path
from functools import lru_cache
SHAPES=frozenset('ABCDEFGHX')
ROOT=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent))
@lru_cache(maxsize=1)
def dictionary():
    # Reuse the included CMU dictionary (Rhubarb distribution, license included).
    p=ROOT/'rhubarb'/'res'/'sphinx'/'cmudict-en-us.dict'
    result={}
    try:
        for line in p.read_text(encoding='utf-8',errors='ignore').splitlines():
            word,*phones=line.split()
            if '(' not in word and phones:result[word.lower()]=phones
    except (OSError,ValueError):pass
    return result

def letter_shapes(word):
    # Only for out-of-dictionary words or when the bundled tool is missing.
    return [('A' if c in 'bmp' else 'G' if c in 'fv' else 'F' if c in 'uw' else 'E' if c=='o' else 'D' if c=='a' else 'C' if c in 'ei' else 'B',1.0) for c in word]

def phone_shape(phone):
    p=re.sub(r'\d','',phone.upper())
    if p in ('M','B','P'):return 'A',.62
    if p in ('F','V'):return 'G',.75
    if p in ('UW','W','OW'):return 'F',1.35
    if p in ('UH','AO','ER','R','OY'):return 'E',1.3
    if p in ('AA','AE','AH','AY'):return 'D',1.4
    if p in ('EH','EY','IH','IY'):return 'C' if p in ('EH','EY') else 'B',1.30
    if p in ('L','TH','DH'):return 'H',.7
    return 'B',.7
def text_cues(text,duration=None):
    phones=[]
    lex=dictionary()
    for word in re.findall(r"[a-z']+",text.lower()):
        phones.extend([phone_shape(p) for p in lex[word]] if word in lex else letter_shapes(word))
    if not phones:return ()
    total=sum(weight for _,weight in phones)
    duration=float(duration if duration is not None else max(.5,total*.085))
    now=0.;out=[]
    for n,w in phones:
        end=now+w/total*duration
        if out and out[-1][2]==n:out[-1]=(out[-1][0],end,n)
        else:out.append((now,end,n))
        now=end
    return tuple(out)

def energy_aligned(pcm,rate,text):
    # Bound linear phoneme cues to the audible region; insert actual pauses.
    n=len(pcm)//2
    if not n or rate<=0:return ()
    block=max(1,int(rate*.02));energies=[]
    for i in range(0,n,block):
        chunk=pcm[2*i:2*min(i+block,n)]
        vals=struct.unpack('<%dh'%(len(chunk)//2),chunk)
        energies.append(math.sqrt(sum(v*v for v in vals)/max(1,len(vals))))
    threshold=max(90,max(energies,default=0)*.055)
    active=[i for i,v in enumerate(energies) if v>=threshold]
    if not active:return ((0,n/rate,'X'),)
    start=active[0]*block/rate;end=min(n/rate,(active[-1]+1)*block/rate)
    seq=text_cues(text,max(.02,end-start));out=[]
    if start:out.append((0,start,'X'))
    for s,e,p in seq:out.append((s+start,e+start,p))
    if end<n/rate:out.append((end,n/rate,'X'))
    return tuple(out)

def validate_cues(data,duration):
    out=[]
    for item in data.get('mouthCues',[]):
        s,e=float(item['start']),float(item['end']);v=item['value']
        if v not in SHAPES or not math.isfinite(s) or not math.isfinite(e) or s<0 or e<=s or e>duration+.2 or (out and s<out[-1][1]-.011):raise ValueError('Invalid lip-sync cue')
        out.append((s,e,v))
    return tuple(out)

def analyze(pcm,rate,text,critical=False,stop=None,executable=None):
    if not pcm or rate<=0:return ()
    duration=len(pcm)/2/rate
    fallback=lambda:energy_aligned(pcm,rate,text)
    if stop is not None and stop.is_set():return ()
    exe=Path(executable) if executable else ROOT/'rhubarb'/('rhubarb.exe' if os.name=='nt' else 'rhubarb')
    if critical or duration>16 or not exe.is_file():return fallback()
    try:
        with tempfile.TemporaryDirectory(prefix='heimdall_lipsync_') as d:
            wav=Path(d)/'voice.wav';out=Path(d)/'cues.json'
            with wave.open(str(wav),'wb') as a:
                a.setnchannels(1);a.setsampwidth(2);a.setframerate(rate);a.writeframes(pcm)
            args=[str(exe),'-q','-r','phonetic','-f','json','--extendedShapes','GHX','-o',str(out),str(wav)]
            # The full word recognizer was much too slow. The phonetic mode
            # analyzed a 4.85s test recording in ~1.15s on this workspace.
            deadline=time.monotonic()+min(3.2,.9+duration*.35)
            with subprocess.Popen(args,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=exe.parent,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
                while proc.poll() is None:
                    if stop is not None and stop.is_set():
                        proc.kill();proc.wait();return ()
                    if time.monotonic()>=deadline:
                        proc.kill();proc.wait();return fallback()
                    time.sleep(.025)
                result=proc.returncode
            if result==0 and out.exists():
                cues=validate_cues(json.loads(out.read_text()),duration)
                if cues:return cues
    except (OSError,ValueError,KeyError,subprocess.TimeoutExpired):pass
    return fallback()

def sample(cues,elapsed):
    """Return previous/current visemes and inbetween progress; anticipatory
    transition is limited by the actual cue length (no random volume flapping).
    """
    if not cues or elapsed<0:return ('X','X',1.)
    prev='X'
    for start,end,shape in cues:
        if elapsed<start:return (prev,'X',1.)
        if elapsed<end:
            transition=min(.11,(end-start)*.55)
            # Start blending at cue boundary and hold actual articulation.
            return prev,shape,min(1.,(elapsed-start)/max(.01,transition))
        prev=shape
    end=cues[-1][1]
    return prev,'X',min(1.,max(0,(elapsed-end)/.10))
