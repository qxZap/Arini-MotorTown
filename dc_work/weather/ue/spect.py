import sys,numpy as np; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from scipy.io import wavfile; from scipy.signal import spectrogram
F=sys.argv[2:]; fig,ax=plt.subplots(len(F),2,figsize=(17,2.7*len(F)),gridspec_kw={"width_ratios":[1,2]})
for i,f in enumerate(F):
    sr,x=wavfile.read(f); x=x/32768; x=x.mean(1) if x.ndim>1 else x
    q=x[:int(.8*sr)]; ax[i][0].plot(np.arange(len(q))/sr,q,lw=.5); ax[i][0].set_ylim(-1,1); ax[i][0].set_title(f.split('/')[-1]+" first 0.8 s",fontsize=8)
    g,t,p=spectrogram(x,sr,nperseg=2048,noverlap=1536); ax[i][1].pcolormesh(t,g,10*np.log10(p+1e-10),vmin=-80,vmax=-25); ax[i][1].set_yscale("symlog",linthresh=100); ax[i][1].set_ylim(20,12000)
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=70)
