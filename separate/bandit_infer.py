"""Bandit v2 (film dialogue / music / effects) inference without its training stack.

Usage: bandit_infer.py <checkpoint-multi.ckpt> <48 kHz stereo.wav> <output prefix> [first seconds only]
Needs a clone of https://github.com/kwatcharasupat/bandit-v2 in ./bandit-v2 and weights from
https://zenodo.org/records/12701995. Writes <prefix>_speech.wav, _music.wav, _sfx.wav and _background.wav (input minus speech).
7.5 minutes take about 2 minutes and 4 GB on an RTX 3080.
"""
import sys,types,time,torch,numpy as np,soundfile as sf
pl=types.ModuleType('pytorch_lightning'); pl.LightningModule=torch.nn.Module; sys.modules['pytorch_lightning']=pl
class Spec(torch.nn.Module):          # stand-ins for torchaudio's (inverse) spectrogram, power=None
    def __init__(s,n_fft=2048,win_length=None,hop_length=512,pad_mode='reflect',window_fn=torch.hann_window,normalized=True,**k):
        super().__init__(); s.n,s.h,s.p,s.nm=n_fft,hop_length,pad_mode,normalized; s.register_buffer('window',window_fn(win_length or n_fft))
    def forward(s,x):
        y=torch.stft(x.reshape(-1,x.shape[-1]),s.n,s.h,s.n,s.window,center=True,pad_mode=s.p,return_complex=True)
        y=y.reshape(x.shape[:-1]+y.shape[-2:]); return y/s.window.pow(2).sum().sqrt() if s.nm else y
class ISpec(Spec):
    def forward(s,x,length=None):
        if s.nm: x=x*s.window.pow(2).sum().sqrt()
        y=torch.istft(x.reshape(-1,*x.shape[-2:]),s.n,s.h,s.n,s.window,center=True,length=length); return y.reshape(x.shape[:-2]+y.shape[-1:])
ta=types.ModuleType('torchaudio'); ta.transforms=types.SimpleNamespace(Spectrogram=Spec,InverseSpectrogram=ISpec); ta.functional=types.SimpleNamespace(); sys.modules['torchaudio']=ta; sys.modules['torchaudio.functional']=ta.functional; ta.__path__=[]
sys.path.insert(0,'bandit-v2')
from src.models.bandit.bandit import Bandit
sd=torch.load(sys.argv[1],map_location='cpu',weights_only=True)['state_dict']
pre='model.'; sd={k[len(pre):]:v for k,v in sd.items() if k.startswith(pre)}
stems=[]
for k in sd:
    if k.startswith('mask_estim.'):
        s=k.split('.')[1]
        if s not in stems: stems.append(s)
print('stems',stems,flush=True)
m=Bandit(in_channels=1,stems=stems,n_bands=64,n_sqm_modules=8,emb_dim=128,rnn_dim=256,rnn_type='GRU',mlp_dim=512,pad_mode='reflect',fs=48000)
r=m.load_state_dict(sd,strict=False); print('missing',list(r.missing_keys)[:5],'unexpected',list(r.unexpected_keys)[:5],flush=True)
m=m.cuda().eval(); FS=48000; W=8*FS; H=FS
x,fs=sf.read(sys.argv[2],dtype='float32',always_2d=True); assert fs==FS
if len(sys.argv)>4: x=x[:int(float(sys.argv[4])*FS)]
x=torch.from_numpy(x.T); n=x.shape[1]; pad=torch.nn.functional.pad(x,(W,W+H)); win=torch.hann_window(W); out={s:torch.zeros_like(pad) for s in stems}; ws=torch.zeros(pad.shape[1]); t=time.time()
jobs=[(c,i) for i in range(0,pad.shape[1]-W+1,H) for c in range(2)]
for i in range(0,pad.shape[1]-W+1,H): ws[i:i+W]+=win
B=4
with torch.inference_mode():
    for k in range(0,len(jobs),B):
        J=jobs[k:k+B]; b=torch.stack([pad[c,i:i+W] for c,i in J])[:,None].cuda()
        o=m({'mixture':{'audio':b}})['estimates']
        for s in stems:
            y=o[s]['audio'].float().cpu()[:,0]
            for q,(c,i) in enumerate(J): out[s][c,i:i+W]+=y[q]*win
for s in stems: sf.write(f'{sys.argv[3]}_{s}.wav',(out[s]/ws.clamp(min=1e-3))[:,W:W+n].T.numpy(),FS,subtype='FLOAT')
sf.write(f'{sys.argv[3]}_background.wav',(x-(out['speech']/ws.clamp(min=1e-3))[:,W:W+n]).T.numpy(),FS,subtype='FLOAT')
print('done %.0f s, peak GPU %.1f GB'%(time.time()-t,torch.cuda.max_memory_allocated()/1e9))
