"""Fixed-camera avatar compositing. All ordinary speech changes stay near the lips.
The approved portrait is never translated, rescaled or cropped during animation;
only local expression layers and light on the existing halo change.
"""
from functools import lru_cache
import math
from PIL import Image, ImageDraw, ImageFilter, ImageChops

REFERENCE_SIZE=416
MOUTH_STEPS=32
RING_STEPS=240
RING_SECONDS=9.6
# Mask boundaries are in the authored 416px reference coordinates.
MOUTH_BOX=(148,183,267,250)

def feather_ellipse(box, radius):
    m=Image.new('L',(REFERENCE_SIZE,REFERENCE_SIZE),0)
    ImageDraw.Draw(m).ellipse(box,fill=255)
    return m.filter(ImageFilter.GaussianBlur(radius))

def clipped_mask(box,shape,blur):
    mask=Image.new('L',(REFERENCE_SIZE,REFERENCE_SIZE),0)
    draw=ImageDraw.Draw(mask)
    if shape=='ellipse':draw.ellipse(box,fill=255)
    else:draw.polygon(box,fill=255)
    return mask.filter(ImageFilter.GaussianBlur(blur))

def shift(im,dx,dy):
    return im.transform(im.size,Image.Transform.AFFINE,(1,0,-dx,0,1,-dy),Image.Resampling.BICUBIC)

def localized(base,other,mask,dx=0,dy=0):
    # The contribution of the aligned reference is confined to the mask.
    return Image.composite(shift(other,dx,dy) if dx or dy else other,base,mask)

class PortraitLayers:
    def __init__(self,source):
        self.source=source
        self.base=source('idle')
        self.mouth_mask=feather_ellipse((160,188,255,242),4)
        # Explicitly zero outside the mouth/adjacent beard region. This also
        # guarantees byte-identical background pixels across every speech frame.
        bounded=Image.new('L',self.base.size,0)
        bounded.paste(self.mouth_mask.crop(MOUTH_BOX),MOUTH_BOX[:2])
        self.mouth_mask=bounded
        # These shifts align the generated lips to the exact upper-lip position
        # in the master artwork. The full head isn't shifted, only the donor.
        self.mouth_keys=[self.base]
        for name,dy in [('speak_low',-12),('speak_medium',-4),('speak_high',3)]:
            self.mouth_keys.append(localized(self.base,source(name),self.mouth_mask,0,dy))
        self.eye_mask=feather_ellipse((140,117,276,165),5)
        self.mood_mask=feather_ellipse((151,109,265,244),9)
        self.body_mask=clipped_mask([(104,32),(308,32),(325,216),(348,270),(415,306),(415,415),(0,415),(0,305),(81,264),(100,215)],'poly',9)
        self.sip_mask=clipped_mask([(137,125),(280,125),(308,240),(360,295),(415,325),(415,415),(0,415),(0,320),(62,275),(98,205)],'poly',8)
        self.facepalm_mask=clipped_mask([(100,35),(310,35),(325,230),(415,295),(415,415),(0,415),(0,278),(66,184),(92,100)],'poly',8)
        self._eyes={'blink_closed':(0,-14),'look_left':(0,-14),'look_right':(0,-12),
                    'curious':(0,-12),'alert':(0,-12)}
        self._moods={'think':(0,-19),'disappoint':(0,-13),'exasperate':(0,-7)}
        self.ring_source=self.base.resize((256,256),Image.Resampling.LANCZOS)
        # Extract only the original golden ring in the BACKGROUND, not facial
        # highlights or armor. No artificially drawn circle over the character.
        self.ring_pixels=[]
        for y in range(177):
            for x in range(256):
                ox,oy=x*416/256,y*416/256
                r=math.hypot(ox-208,oy-156)
                if not 145<r<193:continue
                if not (ox<108 or ox>308 or oy<27):continue
                red,g,b=self.ring_source.getpixel((x,y))
                gold=min(1,max(0,(red-b-18)/75))*min(1,max(0,(red-55)/110))
                if gold>.015:
                    self.ring_pixels.append((y*256+x,math.atan2(oy-156,ox-208),gold))

    @lru_cache(maxsize=40)
    def mouth(self,step):
        step=max(0,min(MOUTH_STEPS,int(step)))
        if not step:return self.base
        # 33 levels, not three abrupt full-screen swaps. Piecewise interpolation
        # between the aligned photographic mouth keys.
        p=step/MOUTH_STEPS*3
        i=min(2,int(p));f=p-i
        return Image.blend(self.mouth_keys[i],self.mouth_keys[i+1],f)

    @lru_cache(maxsize=80)
    def pose(self,name):
        if name=='idle':return self.base
        if name.startswith('speak_'):
            return self.mouth({'speak_low':11,'speak_medium':21,'speak_high':32}[name])
        if name=='blink_half':
            return Image.blend(self.base,self.pose('blink_closed'),.55)
        if name in self._eyes:
            dx,dy=self._eyes[name]
            return localized(self.base,self.source(name),self.eye_mask,dx,dy)
        if name in self._moods:
            dx,dy=self._moods[name]
            return localized(self.base,self.source(name),self.mood_mask,dx,dy)
        if '_to_' in name:
            # Existing 4 intermediate frames per deliberate expression/gesture.
            a,rest=name.split('_to_',1);b,num=rest.rsplit('_',1)
            f=int(num)/5;f=f*f*(3-2*f)
            return Image.blend(self.pose(a),self.pose(b),f)
        if name=='facepalm':
            return localized(self.base,self.source(name),self.facepalm_mask)
        if name.startswith('coffee_'):
            return localized(self.base,self.source(name),self.sip_mask)
        return localized(self.base,self.source(name),self.body_mask)

    @lru_cache(maxsize=RING_STEPS)
    def ring_mask(self,phase):
        # Slow, smooth twin traveling light packets and a gentle breathing pulse
        # travel around the engraved gate; image coordinates never change.
        phase=phase%RING_STEPS
        angle=math.tau*phase/RING_STEPS
        out=bytearray(256*256)
        for index,a,weight in self.ring_pixels:
            wave=(.5+.5*math.cos(a-angle))**9
            tail=(.5+.5*math.cos(a-angle+2.7))**14
            breath=.10+.06*math.sin(angle)
            out[index]=int(min(150,255*weight*(breath+.42*wave+.24*tail)))
        return Image.frombytes('L',(256,256),bytes(out)).filter(ImageFilter.GaussianBlur(.45))

    def frame(self,name,size,mouth_step=None,ring_phase=None):
        im=self.mouth(mouth_step) if mouth_step is not None else self.pose(name)
        if size!=REFERENCE_SIZE:im=im.resize((size,size),Image.Resampling.LANCZOS)
        if ring_phase is None:return im
        mask=self.ring_mask(ring_phase)
        if size!=256:mask=mask.resize((size,size),Image.Resampling.BILINEAR)
        return Image.composite(Image.new('RGB',im.size,(255,230,164)),im,mask)
