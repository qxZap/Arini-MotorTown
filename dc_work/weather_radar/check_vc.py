# does a cooked material really read the vertex colour?  check_vc.py <M_x.uexp>: unpacks its DX11 shaders, counts those with a COLOR0 input, fails on 0 (= drawn black)
import re,sys,struct,ctypes,subprocess,tempfile,shutil
O=ctypes.WinDLL('D:/MTLiveMap/tools/oo2core_9_win64.dll').OodleLZ_Decompress; O.restype=ctypes.c_int64
FX='C:/Program Files (x86)/Windows Kits/10/bin/10.0.22000.0/x64/fxc.exe'
b=open(sys.argv[1],'rb').read(); out=tempfile.mkdtemp(); i=c=0
for m in re.finditer(b'\x8c',b):
    s=m.start()
    if s<16: continue
    got=None
    for u,n in ((struct.unpack_from('<I',b,s-20)[0] if s>=20 else 0,struct.unpack_from('<I',b,s-8)[0]),):
        if 200<n<=u<400000 and s+n<=len(b):
            src=b[s:s+n]; d=ctypes.create_string_buffer(u+64)
            r=O(src,ctypes.c_int64(n),d,ctypes.c_int64(u),1,0,0,None,ctypes.c_int64(0),None,None,None,ctypes.c_int64(0),3)
            if r==u: got=d.raw[:u];break
    if not got: continue
    k=got.find(b'DXBC')
    if k<0: print('no dxbc',s,u); continue
    z=struct.unpack_from('<I',got,k+24)[0]; p=f'{out}/{i}.dxbc'; open(p,'wb').write(got[k:k+z])
    subprocess.run([FX,'/nologo','/dumpbin',p,'/Fc',f'{out}/{i}.asm'],capture_output=True); c+='// COLOR                    0 ' in open(f'{out}/{i}.asm').read(); i+=1
shutil.rmtree(out); print(f'{sys.argv[1]}: {c} of {i} shaders read the vertex colour'); sys.exit(not c)
