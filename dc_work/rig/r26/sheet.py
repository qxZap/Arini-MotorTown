from PIL import Image
V=['over','heli','hoist','crane','flare','stair']
for t in ('day','night'):
  S=Image.new('RGB',(1920,1620))
  for i,n in enumerate(V): S.paste(Image.open(f'ren/{t}_{n}.png').convert('RGB').resize((960,540)),(i%2*960,i//2*540))
  S.save(f'sheet_{t}.png')
