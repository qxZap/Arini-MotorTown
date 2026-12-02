import unreal
names = sorted(n for n in dir(unreal) if 'iagara' in n)
open(r'D:\MTLiveMap\ecu_fx_cook\niagara_api.txt', 'w').write('\n'.join(names) + '\n')
for cls in ['NiagaraSystem', 'NiagaraEmitter']:
    c = getattr(unreal, cls, None)
    if c: open(r'D:\MTLiveMap\ecu_fx_cook\niagara_api.txt', 'a').write('\n== ' + cls + '\n' + '\n'.join(m for m in dir(c) if not m.startswith('_')) + '\n')
