"""bp.py asset.uasset word,word : exports whose class/name holds a word, with their properties"""
import sys; sys.path.insert(0,'D:/MTLiveMap/dc_work/cars_hood'); import lights
for p in sys.argv[2:]: print('##',p.split('/')[-1]); lights.show(p,sys.argv[1].split(','))
