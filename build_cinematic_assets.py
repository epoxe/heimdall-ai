"""Offline authoring tool: chroma key, register portraits, and render optical-flow
morph clips. OpenCV and numpy are needed only for asset authoring, not playback.
"""
from pathlib import Path
from PIL import Image
import numpy as np, cv2
import itertools, json
P=Path(__file__).resolve().parent/'heimdall_assets'/'cinematic'
S=416
SHAPES='X A C D B E F G H'.split()
TRANSITIONS=5

def chroma(rgb):
    f=rgb.astype(np.float32);r,g,b=f.transpose(2,0,1)
    excess=b-np.maximum(r,g)
    strength=np.clip((excess-38)/110,0,1)*np.clip((135-g)/85,0,1)
    # Preserve neutral and cyan rim lights; remove only saturated blue matte.
    alpha=np.clip(1-strength,0,1)
    alpha[alpha>.96]=1;alpha[alpha<.04]=0
    f[:,:,2]=np.where(alpha<.95,np.minimum(b,np.maximum(r,g)+20),b)
    return np.dstack((f,alpha*255)).clip(0,255).astype('uint8')

def gray(rgba):return cv2.cvtColor(rgba[:,:,:3],cv2.COLOR_RGB2GRAY)
def register(base,img):
    mask=np.zeros((S,S),np.uint8);mask[40:175,105:312]=255
    # Only the stationary upper face controls the transform; no dynamic zoom.
    try:
        _,warp=cv2.findTransformECC(gray(base),gray(img),np.eye(2,3,dtype=np.float32),cv2.MOTION_TRANSLATION,(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,60,1e-5),inputMask=mask,gaussFiltSize=5)
        warp[:,2]=np.clip(warp[:,2],-12,12)
        return cv2.warpAffine(img,warp,(S,S),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    except cv2.error:return img

def flow(a,b):
    return cv2.calcOpticalFlowFarneback(gray(a),gray(b),None,.5,4,25,5,7,1.5,0)
def premul(a):
    f=a.astype(np.float32)/255; f[:,:,:3]*=f[:,:,3:4];return f
def unpremul(f):
    a=f[:,:,3:4];f[:,:,:3]=np.divide(f[:,:,:3],np.maximum(a,1e-6));return (np.clip(f,0,1)*255+.5).astype(np.uint8)
def save(name,im):
    Image.fromarray(im,'RGBA').save(P/name,format='WEBP',quality=94,method=3,alpha_quality=100)
def build():
    sheet=Image.open(P/'viseme_reference.png').convert('RGB');w,h=sheet.size
    shapes={}
    for i,n in enumerate(SHAPES):
        x,y=i%3,i//3
        crop=sheet.crop((round(x*w/3),round(y*h/3),round((x+1)*w/3),round((y+1)*h/3))).resize((S,S),Image.Resampling.LANCZOS)
        shapes[n]=chroma(np.asarray(crop))
    base=shapes['X']
    for n in SHAPES:
        if n!='X':
            shapes[n]=register(base,shapes[n])
            # Hold the framing, hairline and armor absolutely stable. Register
            # and morph the whole jaw/cheek/face, not a pasted rectangle of lips.
            # Soft, broad anatomical field across the lower face; head silhouette
            # and jaw can naturally deform within the moving region.
            yy,xx=np.mgrid[0:S,0:S]
            field=np.clip((yy-156)/35,0,1)*np.clip((298-yy)/32,0,1)*np.clip((xx-106)/38,0,1)*np.clip((309-xx)/38,0,1)
            field=field*field*(3-2*field)
            shapes[n]=(base.astype(np.float32)*(1-field[:,:,None])+shapes[n].astype(np.float32)*field[:,:,None]+.5).astype(np.uint8)
        save(f'pose_{n}.webp',shapes[n])
    xs,ys=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32)); grid=np.dstack((xs,ys))
    for a,b in itertools.combinations(sorted(SHAPES),2):
        src,dst=shapes[a],shapes[b]; ab=flow(src,dst);ba=flow(dst,src)
        sa,sb=premul(src),premul(dst)
        for j in range(1,TRANSITIONS+1):
            t=j/(TRANSITIONS+1); t=t*t*(3-2*t)
            aa=cv2.remap(sa,grid-t*ab,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            bb=cv2.remap(sb,grid-(1-t)*ba,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
            save(f'morph_{a}{b}_{j}.webp',unpremul((1-t)*aa+t*bb))
    # Retain independent background and full 360-degree gate asset.
    import random,math
    rng=random.Random(948)
    yy,xx=np.mgrid[0:S,0:S]
    glow=np.exp(-(((xx-S*.49)/(S*.73))**2+((yy-S*.35)/(S*.57))**2)*2)
    back=np.stack((2+5*glow,5+14*glow,12+26*glow),axis=2)
    bg=Image.fromarray(back.astype('uint8'),'RGB')
    from PIL import ImageDraw,ImageFilter
    d=ImageDraw.Draw(bg)
    for i in range(200):
        x,y=rng.randrange(S),rng.randrange(S)
        value=rng.randint(45,185)
        d.point((x,y),fill=(int(value*.7),int(value*.84),value))
        if i%25==0:d.ellipse((x-1,y-1,x+1,y+1),fill=(int(value*.6),int(value*.8),value))
    bg.save(P/'space.png')
    (P/'clips.json').write_text(json.dumps({'poses':sorted(SHAPES),'transitions':TRANSITIONS,'size':S,'ring_period_seconds':24,'gate':'bifrost_ring.png','background':'space.png'},indent=2))
    print('Rendered',len(SHAPES),'full-character poses and',len(list(P.glob('morph_*'))),'optical-flow inbetweens')
if __name__=='__main__':build()
