import subprocess,numpy as np,glob
def load(f,sr=8000):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar',str(sr),'-f','f32le','-'],capture_output=True);return np.frombuffer(r.stdout,dtype=np.float32)
SRC={'set1_clean':'clean/Set_1_Clean/ChartMate_Set_1_Clean_Combined.m4a','set2_clean':'clean/Set_2_Clean/ChartMate_Set_2_Clean_Combined.m4a','set3_clean':'clean/Set_3_Clean/ChartMate_Set_3_Clean_Combined.m4a',
     'set1_noise':'noise/Set_1_Severe_Noise/ChartMate_Set_1_Severe_Combined.m4a','set2_noise':'noise/Set_2_Medium_Noise/ChartMate_Set_2_Medium_Combined.m4a','set3_noise':'noise/Set_3_Light_Noise/ChartMate_Set_3_Light_Combined.m4a'}
pairs=[(src,glob.glob('test/%s/*.webm'%run)[0]) for run,src in SRC.items()]  # all six version 1 in-application recordings
for s,w in pairs:
    x=load(s);y=load(w)
    print(w.split('/')[-2],'source %.2f s'%(len(x)/8000),'webm %.2f s'%(len(y)/8000))
    # envelope xcorr to find lag
    seg=x[:8000*60]; 
    import numpy.fft as F
    n=1<<int(np.ceil(np.log2(len(y)+len(seg))))
    c=F.irfft(F.rfft(y,n)*np.conj(F.rfft(seg,n)),n)
    lag=int(np.argmax(c[:len(y)])); 
    m=min(len(x),len(y)-lag); a=x[:m]; b=y[lag:lag+m]
    corr=np.corrcoef(a,b)[0,1]
    # spectral tilt: energy ratio below 300 Hz vs total
    def lowfrac(z):
        Z=np.abs(F.rfft(z[:8000*120]))**2; f=np.linspace(0,4000,len(Z)); return Z[f<300].sum()/Z.sum()
    print('  lag %.2f s, waveform corr after alignment %.3f, low<300Hz energy frac source %.3f webm %.3f'%(lag/8000,corr,lowfrac(x),lowfrac(b)))
