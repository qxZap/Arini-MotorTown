import sys,glob,os
from PIL import Image, ImageDraw
D=r'D:\MTLiveMap\crisp_sky\SkyLab\Saved\storm'; o=sys.argv[1]; n=sys.argv[2:] or sorted(os.path.basename(f)[:-4] for f in glob.glob(D+r'\*.png'))
W,H=900,506; c=2; im=Image.new('RGB',(W*c,H*-(-len(n)//c)))
for i,k in enumerate(n):
    a=Image.open(f'{D}\\{k}.png').convert('RGB').resize((W,H)); ImageDraw.Draw(a).text((6,4),k,fill='yellow'); im.paste(a,(i%c*W,i//c*H))
im.save(o)
