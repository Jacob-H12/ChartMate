#!/usr/bin/env python3
"""Run on the build Mac: inspect Mach-O links and smoke-test packaged tools."""
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import wave

ROOT=Path(__file__).resolve().parents[1]
app=Path(sys.argv[1]).resolve()
runtime=app/'Contents/Resources/runtime'
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))

def get(url,headers=None):
    with opener.open(urllib.request.Request(url,headers=headers or {}),timeout=2) as r:return json.load(r)

def run(args,**kw):
    return subprocess.run(list(map(str,args)),check=True,**kw)

def main():
    if sys.platform!='darwin':raise SystemExit('Run this packaged-app audit on macOS.')
    for f in runtime.rglob('*'):
        if not f.is_file() or f.is_symlink():continue
        kind=subprocess.check_output(['/usr/bin/file','-b',str(f)],text=True)
        if 'Mach-O' not in kind:continue
        deps=subprocess.check_output(['/usr/bin/otool','-L',str(f)],text=True).splitlines()[1:]
        for line in deps:
            # Universal Mach-O output repeats a filename/architecture header.
            if not line.strip() or line.rstrip().endswith(':'):continue
            dep=line.strip().split(' (compatibility')[0]
            if dep.startswith('/') and not dep.startswith(('/usr/lib/','/System/Library/')):
                raise RuntimeError(f'Nonportable library reference in {f.name}: {dep}')
    run(['/usr/bin/codesign','--verify','--deep','--strict',app])
    for binary in (runtime/'ffmpeg/bin/ffmpeg',runtime/'whisper/whisper-cli',runtime/'backend/chartmate-server'):
        arch=subprocess.check_output(['/usr/bin/lipo','-archs',str(binary)],text=True)
        if 'arm64' not in arch:raise RuntimeError('Wrong architecture: '+str(binary))
    with tempfile.TemporaryDirectory(prefix='chartmate-smoke-') as tmp:
        tmp=Path(tmp)
        (tmp/'home').mkdir()
        env={k:v for k,v in os.environ.items() if not k.startswith(('CHARTMATE_','WHISPER_','OLLAMA_','DYLD_','PYTHON'))}
        env.update(PATH='/usr/bin:/bin:/usr/sbin:/sbin',HOME=str(tmp/'home'))
        # Real browser-format fixtures: decode Opus/WebM and AAC/MP4 to 16 kHz WAV.
        for suffix in ('webm','m4a'):
            out=tmp/f'{suffix}.wav'
            run([runtime/'ffmpeg/bin/ffmpeg','-v','error','-i',ROOT/f'tests/fixtures/tone.{suffix}','-ar','16000','-ac','1','-c:a','pcm_s16le',out],env=env)
            with wave.open(str(out)) as w:
                assert w.getframerate()==16000 and w.getnchannels()==1 and w.getnframes()>10000
        with socket.socket() as s:s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        layout=json.loads((runtime/'layout.json').read_text())
        processes=[]
        try:
            ollama=runtime/layout['ollama']
            p=subprocess.Popen([runtime/'backend/chartmate-server','--supervise',ollama,'serve'],env={**env,'CHARTMATE_PARENT_PID':str(os.getpid()),'OLLAMA_HOST':f'127.0.0.1:{port}','OLLAMA_MODELS':str(tmp/'models'),'OLLAMA_NO_CLOUD':'1'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True);processes.append(p)
            for _ in range(100):
                if p.poll() is not None:raise RuntimeError('Packaged Ollama exited during smoke test.')
                try:get(f'http://127.0.0.1:{port}/api/tags');break
                except (OSError,urllib.error.URLError):time.sleep(.3)
            else:raise RuntimeError('Packaged Ollama readiness timed out.')
            token='smoke-test-token'
            env.update(CHARTMATE_DESKTOP='1',CHARTMATE_TOKEN=token,CHARTMATE_PORT='0',CHARTMATE_PARENT_PID=str(os.getpid()),CHARTMATE_FFMPEG=str(runtime/'ffmpeg/bin/ffmpeg'),CHARTMATE_WHISPER_CLI=str(runtime/'whisper/whisper-cli'))
            p=subprocess.Popen([runtime/'backend/chartmate-server'],env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True);processes.append(p)
            import select
            if not select.select([p.stdout],[],[],30)[0]:raise RuntimeError('Packaged Python startup timed out.')
            line=p.stdout.readline()
            if not line:raise RuntimeError('Packaged Python exited before readiness.')
            serverport=json.loads(line)['port'];url=f'http://127.0.0.1:{serverport}/api/status'
            state=get(url,{'X-ChartMate-Desktop':token});assert state['token']==token
            try:get(url)
            except urllib.error.HTTPError as e:assert e.code==403
            else:raise AssertionError('Desktop API allowed a request without its session header.')
        finally:
            for p in processes:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
            for p in processes:
                try:p.wait(timeout=5)
                except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
    print('PASS: bundle linkage, signatures, audio decoding, packaged Python, private Ollama, API access control.')
    print('Still required: launch the GUI, download models, test microphone/LLM/offline mode on the target Mac.')

if __name__=='__main__':main()
