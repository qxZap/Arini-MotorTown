cd /d/MTLiveMap/dc_work/tests; python hand.py "$@" "shot h1" | grep -v "shot\|screensh\|BATCH" | cut -c1-240; python -c "
import glob,os;from PIL import Image
f=max(glob.glob(r'D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Binaries\Win64\plugins\logs\autobench\*_h1.png'),key=os.path.getmtime);Image.open(f).resize((1290,699)).save('out/h.jpg',quality=88)"
