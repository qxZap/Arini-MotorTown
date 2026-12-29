import sys,glob,os;from PIL import Image
A=r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Binaries\Win64\plugins\logs\autobench"
o,*t=sys.argv[1:]; f=[max(glob.glob(f"{A}\\*_{x}.png"),key=os.path.getmtime) for x in t]
s=Image.new("RGB",(1936,509*((len(f)+1)//2)))
for i,n in enumerate(f): s.paste(Image.open(n).crop((0,30,1936,1048)).resize((968,509)),(968*(i%2),509*(i//2)))
s.save(o,quality=88)
