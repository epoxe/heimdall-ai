"""Author fixed-camera expression keyframes and pre-rendered 30fps clips."""
import json, math, wave
from pathlib import Path
from PIL import Image
import numpy as np,cv2
from build_cinematic_assets import P,S,chroma,register,flow,premul,unpremul

def save(name,im):
    # Lossless assets keep all untouched pixels bit-identical to the neutral pose.
    Image.fromarray(im,'RGBA').save(P/name,format='WEBP',lossless=True,method=4,exact=True)

base=np.asarray(Image.open(P/'pose_X.webp').convert('RGBA'))
sheet=Image.open(P/'expressions187_reference.png').convert('RGB')
w,h=sheet.size
poses={'idle':base}
yy,xx=np.mgrid[0:S,0:S]
# Entire face, including eyebrows, cheeks and jaw. Preserve hair and armor.
m=np.clip((yy-82)/31,0,1)*np.clip((306-yy)/31,0,1)*np.clip((xx-106)/32,0,1)*np.clip((310-xx)/32,0,1)
m=m*m*(3-2*m);m=m[:,:,None]
for i,n in enumerate(('smile','laugh_open','smirk','yawn')):
    x,y=i%2,i//2
    arr=chroma(np.asarray(sheet.crop((round(x*w/2),round(y*h/2),round((x+1)*w/2),round((y+1)*h/2))).resize((S,S),Image.Resampling.LANCZOS)))
    arr=register(base,arr)
    poses[n]=(base*(1-m)+arr*m+.5).astype(np.uint8)
for n in poses:
    if n!='idle':save('gesture_x_'+n+'.webp',poses[n])

xs,ys=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32));grid=np.dstack((xs,ys))
def morph(a,b,steps=9):
    src,dst=poses[a],poses[b]
    ab,ba=flow(src,dst),flow(dst,src)
    names=['idle' if a=='idle' else 'x_'+a]
    for j in range(1,steps):
        t=j/steps
        aa=cv2.remap(premul(src),grid-t*ab,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        bb=cv2.remap(premul(dst),grid-(1-t)*ba,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        im=unpremul(aa*(1-t)+bb*t)
        # Ensure even interpolated frames leave the outer portrait unchanged.
        im=np.where(m==0,base,im).astype(np.uint8)
        name=f'x_{a}_{b}_{j}';save('gesture_'+name+'.webp',im);names.append(name)
    names.append('idle' if b=='idle' else 'x_'+b)
    return names

smile=morph('idle','smile',10);laugh=morph('smile','laugh_open',10)
smirk=morph('idle','smirk',12);yawn=morph('idle','yawn',15)
def ease(t):t=max(0,min(1,t));return t*t*(3-2*t)
def sample(names,x):return names[round(ease(x)*(len(names)-1))]
def clip(seconds,chooser):
    count=round(seconds*30);frames=[]
    for i in range(count):
        ms=round((i+1)*seconds*1000/count)-round(i*seconds*1000/count)
        name=chooser(i*seconds/count)
        if frames and frames[-1]['sprite']==name:frames[-1]['ms']+=ms
        else:frames.append({'sprite':name,'ms':ms})
    return {'loop':False,'frames':frames}
with wave.open(str(P.parent.parent/'Sound_Previews'/'R5_Sinister_Heavy_Laugh.wav')) as f:
    rate=f.getframerate();pcm=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2').astype(float)
seconds=len(pcm)/rate
def laugh_frame(t):
    if t<.13:return sample(smile,t/.13)
    if t>seconds-.24:return sample(smile,(seconds-t)/.24)
    start=max(0,int((t-.025)*rate));end=min(len(pcm),int((t+.055)*rate))
    rms=math.sqrt(float(np.mean(pcm[start:end]**2))) if end>start else 0.
    # Laugh mouth follows the actual laugh clip's pulses rather than random motion.
    return sample(laugh,min(1.,rms/2400))
def held(names,t,total,enter,leave):
    return sample(names,t/enter if t<enter else (total-t)/leave if t>total-leave else 1)
clips={'laugh':clip(seconds,laugh_frame),
       'smirk':clip(2.35,lambda t:held(smirk,t,2.35,.43,.53)),
       'yawn':clip(3.6,lambda t:held(yawn,t,3.6,.85,1.0))}
# The last frame always returns to neutral.
for spec in clips.values():spec['frames'][-1]['sprite']='idle'
(P/'extra_clips.json').write_text(json.dumps(clips,indent=2))
print('Compiled',len(list(P.glob('gesture_x_*.webp'))),'fixed-camera expression frames')
