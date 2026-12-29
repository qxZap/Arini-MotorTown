from PIL import Image, ImageDraw, ImageFont          # joins stills.py's pictures into Downloads
B = lambda p: Image.open(p).convert('RGB').point(lambda v: int(255 * (v / 255) ** .62)); s = Image.new('RGB', (1920, 1710), 'white'); d = ImageDraw.Draw(s); f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 22)
for r, (n, t) in enumerate((('EU', 'European dealer'), ('US', 'American dealer'), ('Police', 'Police station'))):
    for c, w in enumerate(('before', 'after')): s.paste(B(f'_{n}_{w}.png').resize((960, 570)), (c * 960, r * 570)); d.rectangle((c * 960, r * 570, c * 960 + 330, r * 570 + 32), fill='white'); d.text((c * 960 + 8, r * 570 + 4), f'{t}, {w}', font=f, fill='black')
s.save('C:/Users/Milea/Downloads/BT_old_car_parks_before_after.png'); B('_boards.png').crop((0, 0, 1920, 800)).save('C:/Users/Milea/Downloads/BT_dealer_pictures.png')
