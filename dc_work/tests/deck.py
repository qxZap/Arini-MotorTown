"""python deck.py : TP argument for the spot beside the Deck Control Unit, from the last PerfLab line of the trawler (WHERE / WHERE tgt)"""
import re,glob,os,math
L=open(max(glob.glob(r"D:\SteamLibrary\steamapps\common\Motor Town\MotorTown\Binaries\Win64\plugins\logs\PerfLab\*"),key=os.path.getmtime),errors="ignore").read()
x,y,z,yaw=[float(v) for v in re.findall(r"Boat_Trawler_Kd1_C (-?\d+),(-?\d+),(-?\d+) pyr \S+ (\S+) ",L)[-1]]; a=math.radians(yaw); f=(math.cos(a),math.sin(a)); r=(-f[1],f[0])
print("%.0f,%.0f,%.0f,%.0f"%(x-f[0]*1286+r[0]*242,y-f[1]*1286+r[1]*242,z+330,yaw))
