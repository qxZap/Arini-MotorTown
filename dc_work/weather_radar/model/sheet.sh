cd "$(dirname "$0")/.."; "$(ls -d "/c/Program Files/Blender Foundation/"*/blender.exe | tail -1)" -b --python model/radar_model.py -- out/model 2>&1 | grep "RADARMODEL\|Error\|assert"
python -c "
from PIL import Image
o=Image.new('RGB',(2200,900))
for i,k in enumerate(['front','close']): o.paste(Image.open(f'out/model/BT_weatherradar_model_{k}.png').convert('RGB'),(i*1100,0))
o.save('out/model/sheet.png')"
