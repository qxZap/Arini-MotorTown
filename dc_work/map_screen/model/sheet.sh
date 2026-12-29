cd "$(dirname "$0")/.."; "$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)" -b --python model/map_model.py -- out/model 2>&1 | grep "MAPMODEL\|DECKMODEL\|Error\|assert"
python -c "
from PIL import Image
o=Image.new('RGB',(2000,900))
for i,k in enumerate(['front','back']): o.paste(Image.open(f'out/model/{k}.png').convert('RGB'),(i*1000,0))
o.save('out/model/BT_mapscreen_model.png')"
