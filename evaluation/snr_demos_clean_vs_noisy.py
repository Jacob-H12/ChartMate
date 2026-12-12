import subprocess, numpy as np, sys
def load(f):
    r=subprocess.run(['ffmpeg','-v','error','-i',f,'-ac','1','-ar','16000','-f','f32le','-'],capture_output=True)
    return np.frombuffer(r.stdout,dtype=np.float32)
for c,n in [('Demo_01_clean/ChartMate_Demo_01_clean.wav','Demo_01_noisy/ChartMate_Demo_01_noisy.wav'),('ChartMate_Demo_02_clean.wav','ChartMate_Demo_02_noisy.wav'),('ChartMate_Demo_03_clean.wav','ChartMate_Demo_03_noisy.wav')]:
    x=load(c); y=load(n); m=min(len(x),len(y)); x=x[:m]; y=y[:m]
    # best gain fit y = g*x + noise
    g=float(np.dot(x,y)/np.dot(x,x)); nz=y-g*x
    # active speech frames: 30 ms frames with clean energy above -35 dB of max
    fl=480; F=m//fl; xe=(x[:F*fl].reshape(F,fl)**2).mean(1); ne=(nz[:F*fl].reshape(F,fl)**2).mean(1)
    act=xe>xe.max()*10**(-35/10)
    snr_all=10*np.log10((g*g*xe.mean())/ne.mean()); snr_act=10*np.log10((g*g*xe[act].mean())/ne.mean())
    corr=np.corrcoef(x,y)[0,1]
    print(n, 'dur %.2f s'%(m/16000),'gain %.3f'%g,'corr %.3f'%corr,'SNR overall %.1f dB'%snr_all,'SNR active-speech %.1f dB'%snr_act,'active frac %.2f'%act.mean())
