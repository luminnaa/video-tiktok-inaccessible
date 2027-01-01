# Façades, pain et affiche, dessinés par code.
from PIL import Image,ImageDraw,ImageFilter,ImageFont
import random,numpy as np
R=random.Random(4)
def bruit(im,a):x=np.asarray(im).astype(float);x+=np.random.default_rng(1).normal(0,a,x.shape[:2])[...,None];return Image.fromarray(x.clip(0,255).astype('u1'))
for k,(mur,vol) in enumerate([((120,104,88),(46,66,74)),((96,84,80),(80,44,40)),((132,118,96),(50,70,54)),((88,92,100),(60,60,84))]):
    w,h=1024,1536;c=Image.new('RGB',(w,h),mur);e=Image.new('RGB',(w,h),(0,0,0));d=ImageDraw.Draw(c);D=ImageDraw.Draw(e)
    for i in range(9000):x,y=R.random()*w,R.random()*h;q=R.randint(-16,16);d.rectangle([x,y,x+R.random()*26,y+2],fill=tuple(max(0,m+q) for m in mur))
    for r in range(4):
        y=60+r*300;d.rectangle([0,y+255,w,y+268],fill=tuple(int(m*1.25) for m in mur))
        for cc in range(4):
            x=60+cc*240;lit=R.random()<.45;col=R.choice([(255,190,105),(255,214,150),(255,170,80),(150,200,255)]);f=R.uniform(.35,1)
            d.rectangle([x-10,y-10,x+150,y+225],fill=tuple(int(m*1.3) for m in mur));g=tuple(int(v*f) for v in col) if lit else (18,26,36);d.rectangle([x,y,x+140,y+215],fill=g)
            if lit:
                D.rectangle([x,y,x+140,y+215],fill=g)
                if R.random()<.6:
                    for s in(0,1):D.rectangle([x+s*100,y,x+40+s*100,y+215],fill=tuple(int(v*.55) for v in g))
            for X in(x+66,):d.rectangle([X,y,X+8,y+215],fill=(60,56,52));D.rectangle([X,y,X+8,y+215],fill=(0,0,0))
            d.rectangle([x,y+70,x+140,y+77],fill=(60,56,52));D.rectangle([x,y+70,x+140,y+77],fill=(0,0,0))
            for s in(-1,1):X=x-48 if s<0 else x+150;d.rectangle([X,y-6,X+38,y+221],fill=vol);[d.line([X+3,y+j*12,X+35,y+j*12],fill=tuple(int(v*.6) for v in vol),width=3) for j in range(18)]
            d.rectangle([x-14,y+190,x+154,y+196],fill=(20,20,22));[d.line([x-14+j*14,y+150,x-14+j*14,y+196],fill=(20,20,22),width=2) for j in range(13)];d.line([x-14,y+150,x+154,y+150],fill=(20,20,22),width=3)
    bruit(c.filter(ImageFilter.GaussianBlur(.7)),7).save(f'tex/mur{k}.png');e.filter(ImageFilter.GaussianBlur(1.2)).save(f'tex/lum{k}.png')
w,h=2048,512;c=Image.new('RGB',(w,h),(176,104,44));d=ImageDraw.Draw(c,'RGBA')
for i in range(5200):x,y,r=R.random()*w,R.random()*h,2+R.random()*22;q=R.random()<.5;d.ellipse([x-r,y-r*.7,x+r,y+r*.7],fill=(232,178,104,20) if q else (96,44,12,22))
b=Image.new('L',(w,h),110)
B=ImageDraw.Draw(b)
for i in range(9):
    x=130+i*224;p=[(x-130,150),(x-30,205),(x+110,352),(x+20,322),(x-90,226)];d.polygon(p,fill=(238,204,146,255));d.line(p+[p[0]],fill=(112,56,20,255),width=9);B.polygon(p,fill=200);B.line(p[:3],fill=255,width=16)
for i in range(7000):x,y=R.random()*w,R.random()*h;r=1+R.random()*3;B.ellipse([x-r,y-r,x+r,y+r],fill=R.randint(80,150))
c.filter(ImageFilter.GaussianBlur(2)).save('tex/pain.png');b.filter(ImageFilter.GaussianBlur(3)).save('tex/pain-relief.png')
