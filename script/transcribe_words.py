"""Word timings of a recording with faster-whisper (GPU). Usage: transcribe_words.py <audio> <out.json> <language> [context prompt]"""
import sys,json,subprocess,numpy as np
from faster_whisper import WhisperModel
x=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',sys.argv[1],'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True,check=True).stdout,np.float32)
S,_=WhisperModel('large-v3',device='cuda',compute_type='float16').transcribe(x,language=sys.argv[3],word_timestamps=True,condition_on_previous_text=False,vad_filter=True,
    vad_parameters=dict(min_silence_duration_ms=250),beam_size=5,initial_prompt=sys.argv[4] if len(sys.argv)>4 else None)
W=[[round(w.start,2),round(w.end,2),w.word.strip(),round(w.probability,2)] for s in S for w in s.words]
json.dump(W,open(sys.argv[2],'w',encoding='utf-8'),ensure_ascii=False); print(len(W),'words')
