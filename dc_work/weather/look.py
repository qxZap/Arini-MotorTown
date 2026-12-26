from PIL import Image,ImageDraw
import os,sys
S=os.path.join(os.path.dirname(os.path.abspath(__file__)),'shots',sys.argv[1]); T=os.environ['TEMP']
g=lambda n:Image.open(os.path.join(S,n+'.png')).convert('RGB')
def tile(names,out,cols=2,w=950,crop=None):
    names=[n for n in names if os.path.exists(os.path.join(S,n+'.png'))]; h=None
    for i,n in enumerate(names):
        a=g(n); W,H=a.size
        if crop: a=a.crop((int(W*crop[0]),int(H*crop[1]),int(W*crop[2]),int(H*crop[3])))
        a=a.resize((w,int(w*a.size[1]/a.size[0])))
        if h is None: h=a.size[1]; o=Image.new('RGB',(w*cols,h*-(-len(names)//cols)))
        ImageDraw.Draw(a).text((w//3,h-30),n,fill='red',font_size=24); o.paste(a,(i%cols*w,i//cols*h))
    o.save(os.path.join(T,out))
bf=lambda *n:[f"{x}_{k}" for x in n for k in ('before','after')]
if sys.argv[1]=='s2': tile(bf('high','mid','peak'),'a.png'); tile(bf('far_sea','far_plane','far_hill'),'b.png',crop=(.2,.3,.8,.9))
else: tile([n[:-4] for n in sorted(os.listdir(S)) if n.startswith('far') or 'bank' in n or n.startswith('storm_') or 'sea_clear' in n],'b.png',crop=(.15,.25,.85,.9))
tile([n[:-4] for n in sorted(os.listdir(S)) if any(k in n for k in ('storm_1','off','storm_2','storm_w','home','off'))],'c.png',3,640)
