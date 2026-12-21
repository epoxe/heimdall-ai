"""Pre-render four new expression clips with a fixed portrait and lossless edges."""
import json
from PIL import Image
import numpy as np,cv2
from build_cinematic_assets import P,S,chroma,register,flow,premul,unpremul

base=np.asarray(Image.open(P/'pose_X.webp').convert('RGBA'))
sheet=Image.open(P/'idle189_reference.png').convert('RGB')
w,h=sheet.size
yy,xx=np.mgrid[0:S,0:S]
mask=np.clip((yy-82)/31,0,1)*np.clip((306-yy)/31,0,1)*np.clip((xx-106)/32,0,1)*np.clip((310-xx)/32,0,1)
mask=(mask*mask*(3-2*mask))[:,:,None]
xs,ys=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32));grid=np.dstack((xs,ys))
src=premul(base)
def save(name,array):
    Image.fromarray(array,'RGBA').save(P/('gesture_i189_'+name+'.webp'),format='WEBP',lossless=True,method=4,exact=True)
def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)
def make_clip(name,idx,total,enter,leave,steps):
    x,y=idx%2,idx//2
    raw=np.asarray(sheet.crop((round(x*w/2),round(y*h/2),round((x+1)*w/2),round((y+1)*h/2))).resize((S,S),Image.Resampling.LANCZOS))
    pose=register(base,chroma(raw))
    pose=(base*(1-mask)+pose*mask+.5).astype(np.uint8)
    save(name,pose)
    ab,ba=flow(base,pose),flow(pose,base);dst=premul(pose)
    names=['idle']
    for j in range(1,steps):
        t=j/steps
        aa=cv2.remap(src,grid-t*ab,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        bb=cv2.remap(dst,grid-(1-t)*ba,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
        im=unpremul(aa*(1-t)+bb*t)
        im=np.where(mask==0,base,im).astype(np.uint8)
        n=f'{name}_{j:02}';save(n,im);names.append('i189_'+n)
    names.append('i189_'+name)
    count=round(total*30);frames=[]
    for i in range(count):
        t=i*total/count
        fraction=smooth(t/enter if t<enter else (total-t)/leave if t>total-leave else 1)
        sprite=names[round(fraction*steps)]
        if i==count-1:sprite='idle'
        ms=round((i+1)*total*1000/count)-round(i*total*1000/count)
        if frames and frames[-1]['sprite']==sprite:frames[-1]['ms']+=ms
        else:frames.append({'sprite':sprite,'ms':ms})
    return {'loop':False,'frames':frames}

specs=[('instrument_check',2.8,.5,.65,12),('eye_roll',1.9,.5,.65,12),
       ('sigh',3.3,.8,.9,15),('wink',1.5,.4,.55,10)]
clips={n:make_clip(n,i,total,enter,leave,steps) for i,(n,total,enter,leave,steps) in enumerate(specs)}
(P/'idle_clips189.json').write_text(json.dumps(clips,indent=2))
print('Built',len(list(P.glob('gesture_i189_*.webp'))),'new fixed-camera frames.')
