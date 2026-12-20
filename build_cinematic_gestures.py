import json
from PIL import Image
import numpy as np,cv2
from build_cinematic_assets import P,S,chroma,register,flow,premul,unpremul,save
base=np.asarray(Image.open(P/'pose_X.webp').convert('RGBA'))
sheet=Image.open(P/'gesture_reference.png').convert('RGB');w,h=sheet.size
poses={'idle':base}
names=['blink_closed','look_left','look_right','curious','think','disappoint','exasperate','facepalm','coffee_sip']
for i,n in enumerate(names):
 x,y=i%3,i//3
 arr=chroma(np.asarray(sheet.crop((round(x*w/3),round(y*h/3),round((x+1)*w/3),round((y+1)*h/3))).resize((S,S),Image.Resampling.LANCZOS)))
 poses[n]=register(base,arr)
 # Fix exact outer portrait except for intentional hand gestures.
 if n not in ('facepalm','coffee_sip'):
  yy,xx=np.mgrid[0:S,0:S];m=np.clip((yy-88)/30,0,1)*np.clip((295-yy)/35,0,1)*np.clip((xx-107)/32,0,1)*np.clip((311-xx)/32,0,1);m=m*m*(3-2*m)
  poses[n]=(base*(1-m[:,:,None])+poses[n]*m[:,:,None]+.5).astype(np.uint8)
xs,ys=np.meshgrid(np.arange(S,dtype=np.float32),np.arange(S,dtype=np.float32));grid=np.dstack((xs,ys));cache={}
def interp(src,dst,f):
 if src==dst:return poses[src]
 a,b=poses[src],poses[dst]
 if (src,dst) not in cache:cache[src,dst]=(flow(a,b),flow(b,a))
 ab,ba=cache[src,dst]
 aa=cv2.remap(premul(a),grid-f*ab,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
 bb=cv2.remap(premul(b),grid-(1-f)*ba,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
 return unpremul(aa*(1-f)+bb*f)
poses['blink_half']=interp('idle','blink_closed',.5);poses['alert']=poses['curious']
poses['coffee_low']=interp('idle','coffee_sip',.3);poses['coffee_raise']=interp('idle','coffee_sip',.7);poses['coffee_satisfied']=interp('coffee_sip','idle',.72)
spec=json.loads((P.parent/'animations.json').read_text())
for n in spec['sprites']:
 if n.startswith('speak_'):continue
 if n not in poses and '_to_' in n:
  a,r=n.split('_to_',1);b,j=r.rsplit('_',1);f=int(j)/5;poses[n]=interp(a,b,f*f*(3-2*f))
 if n in poses:save('gesture_'+n+'.webp',poses[n])
print('gesture sprites:',len(list(P.glob('gesture_*'))))
