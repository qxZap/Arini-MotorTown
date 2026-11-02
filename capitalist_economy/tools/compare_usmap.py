# Parse two .usmap files (v0-v4, uncompressed) and report type/enum differences.
# Usage: python compare_usmap.py <old.usmap> <new.usmap>
import struct,sys,collections
def parse(path):
    d=open(path,'rb').read(); ver=d[2]; p=3
    if ver>=1:
        hv=struct.unpack_from('<i',d,p)[0]; p+=4
        assert hv==0
    comp=d[p]; p+=1; cs,ds=struct.unpack_from('<II',d,p); p+=8; assert comp==0
    def u(f):
        nonlocal p; v=struct.unpack_from(f,d,p); p+=struct.calcsize(f); return v[0]
    names=[]
    for _ in range(u('<I')):
        l=u('<h') if ver>=2 else u('<B'); names.append(d[p:p+l].decode('utf-8','replace')); p+=l
    N=lambda: (lambda i: None if i<0 else names[i])(u('<i'))
    enums={}
    for _ in range(u('<i')):
        en=N(); c=u('<h') if ver>=3 else u('<B'); vals=[]
        for _ in range(c):
            v=u('<q') if ver>=4 else None; vals.append((v,N()))
        enums[en]=vals
    T={0:'Byte',1:'Bool',2:'Int',3:'Float',4:'Object',5:'Name',6:'Delegate',7:'Double',8:'Array',9:'Struct',10:'Str',11:'Text',12:'Interface',13:'MCDelegate',14:'Weak',15:'Lazy',16:'Asset',17:'Soft',18:'U64',19:'U32',20:'U16',21:'I64',22:'I16',23:'I8',24:'Map',25:'Set',26:'Enum',27:'FieldPath',28:'Optional',29:'Utf8',30:'Ansi',255:'UNKNOWN'}
    def ty():
        t=u('<B'); s=T.get(t,f'?{t}')
        if t==26: inner=ty(); return f'Enum<{inner},{N()}>'
        if t==9: return f'Struct<{N()}>'
        if t in (8,25,28): return f'{s}<{ty()}>'
        if t==24: k=ty(); v=ty(); return f'Map<{k},{v}>'
        return s
    structs={}
    for _ in range(u('<i')):
        sn=N(); sup=N(); tot=u('<H'); cnt=u('<H'); props=[]
        for _ in range(cnt):
            idx=u('<H'); ad=u('<B'); pn=N(); props.append((idx,pn,ty()))
        if sn not in structs: structs[sn]=(sup,props)
    return enums,structs
if __name__=='__main__':
    eo,so=parse(sys.argv[1]); en,sn=parse(sys.argv[2])
    bad=collections.Counter(); ex={}
    diff=0
    for k,(sup,props) in sn.items():
        for i,pn,t in props:
            if 'UNKNOWN' in t: bad[t]+=1; ex.setdefault(t,f'{k}.{pn}')
        if k in so:
            a={p[1]:p[2] for p in so[k][1]}; b={p[1]:p[2] for p in props}
            for pn in set(a)&set(b):
                if a[pn]!=b[pn]: diff+=1; ex.setdefault(('d',a[pn],b[pn]),f'{k}.{pn}')
    print('unknown-containing props:',sum(bad.values()))
    for t,c in bad.most_common(12): print(' ',c,t,ex[t])
    print('full-type differences on shared props:',diff)
    for k,v in list(ex.items()):
        if isinstance(k,tuple): print('  ',k[1],'->',k[2],v)
    ev=sum(1 for k in en if k in eo and [x[1] for x in eo[k]]==[x[1] for x in en[k]] and [x[0] for x in eo[k]]==[x[0] for x in en[k]])
    print('enums identical',ev,'of shared',sum(1 for k in en if k in eo), '| EMTVehiclePartSlot Utility9 value', [v for v,nm in en.get('EMTVehiclePartSlot',[]) if nm=='Utility9'])
