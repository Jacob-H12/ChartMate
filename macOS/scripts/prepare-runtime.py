#!/usr/bin/env python3
"""Build minimal audio tools and bundle the complete native Ollama distribution."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
# FFmpeg's makefiles do not reliably support spaces in build/install paths.
# Use a private deterministic native-build directory outside the user's project path.
WORK = Path('/private/tmp') / ('chartmate-native-' + str(os.getuid()) + '-' + hashlib.sha256(str(ROOT).encode()).hexdigest()[:10])
RUNTIME = ROOT / 'runtime'
CACHE = ROOT / '.build/downloads'
VERSIONS = {'whisper': 'v1.7.6', 'ffmpeg': '8.1.3', 'ollama': 'v0.40.16'}

def run(args, cwd=None):
    print('+', ' '.join(map(str, args)), flush=True)
    subprocess.run(list(map(str, args)), cwd=cwd, check=True)

def download(url, dest, expected=None):
    if not dest.exists():
        partial = dest.with_suffix(dest.suffix + '.part')
        run(['/usr/bin/curl', '--fail', '--location', '--retry', '3', '--proto', '=https', '--proto-redir', '=https', '-o', partial, url])
        partial.replace(dest)
    digest = hashlib.file_digest(dest.open('rb'), 'sha256').hexdigest()
    if expected and digest != expected:
        dest.unlink()
        raise RuntimeError('Checksum mismatch: ' + dest.name + '. Rerun the build.')
    return digest

def unpack(archive, target):
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive) as t:
        t.extractall(target, filter='data')

def dependencies(file):
    return [line.strip().split(' (compatibility')[0] for line in subprocess.check_output(['/usr/bin/otool','-L',str(file)],text=True).splitlines()[1:]]

def relocate_ffmpeg(prefix):
    files = [prefix/'bin/ffmpeg'] + [p for p in (prefix/'lib').glob('*.dylib') if not p.is_symlink()]
    for f in files:
        for dep in dependencies(f):
            if dep.startswith(str(prefix)+'/lib/'):
                new = ('@loader_path/../lib/' if f.parent.name=='bin' else '@loader_path/') + Path(dep).name
                run(['/usr/bin/install_name_tool','-change',dep,new,f])
        if f.suffix=='.dylib':run(['/usr/bin/install_name_tool','-id','@loader_path/'+f.name,f])
        run(['/usr/bin/codesign','--force','--sign','-',f])

def main():
    if sys.platform!='darwin':raise SystemExit('Native runtime must be built on macOS.')
    for p in (WORK,RUNTIME,CACHE,RUNTIME/'licenses'):p.mkdir(parents=True,exist_ok=True)
    WORK.chmod(0o700)
    stamp=RUNTIME/'native-build.json'
    if stamp.exists() and json.loads(stamp.read_text()).get('versions')==VERSIONS:
        print('Using previously built native tools. Delete runtime/native-build.json to rebuild.');return
    manifest={'versions':VERSIONS,'sha256':{}}
    jobs=str(min(os.cpu_count() or 4,4))
    # Minimal, shared-library LGPL build. No Homebrew FFmpeg dependencies are copied.
    ff_archive=CACHE/f'ffmpeg-{VERSIONS["ffmpeg"]}.tar.xz'
    manifest['sha256'][ff_archive.name]=download(f'https://ffmpeg.org/releases/{ff_archive.name}',ff_archive)
    unpack(ff_archive,WORK)
    source=WORK/f'ffmpeg-{VERSIONS["ffmpeg"]}';prefix=WORK/'ffmpeg-install'
    run([source/'configure',f'--prefix={prefix}','--cc=clang','--arch=arm64','--target-os=darwin',
         '--disable-autodetect','--disable-everything','--disable-programs','--enable-ffmpeg',
         '--disable-doc','--disable-debug','--disable-static','--enable-shared','--disable-network',
         '--disable-avdevice','--disable-swscale','--disable-videotoolbox','--disable-audiotoolbox',
         '--enable-protocol=file,pipe','--enable-demuxer=matroska,mov,ogg,wav',
         '--enable-decoder=opus,vorbis,aac,pcm_s16le,pcm_s24le,pcm_s32le,pcm_f32le,pcm_f64le',
         '--enable-parser=opus,vorbis,aac','--enable-encoder=pcm_s16le','--enable-muxer=wav',
         '--enable-filter=aresample,aformat,anull','--extra-cflags=-mmacosx-version-min=14.0',
         '--extra-ldflags=-mmacosx-version-min=14.0'],cwd=source)
    run(['make','-j',jobs],cwd=source);run(['make','install'],cwd=source)
    relocate_ffmpeg(prefix)
    if (RUNTIME/'ffmpeg').exists():shutil.rmtree(RUNTIME/'ffmpeg')
    shutil.copytree(prefix,RUNTIME/'ffmpeg',symlinks=True)
    shutil.copy2(source/'COPYING.LGPLv2.1',RUNTIME/'licenses/FFmpeg-LGPL-2.1.txt')
    shutil.copy2(ff_archive,RUNTIME/'licenses'/ff_archive.name)
    shutil.copy2(source/'ffbuild/config.log',RUNTIME/'licenses/ffmpeg-config.log')
    # MIT Whisper; Metal code embedded so the app does not need the source tree.
    whisper_archive=CACHE/f'whisper-{VERSIONS["whisper"]}.tar.gz'
    manifest['sha256'][whisper_archive.name]=download(f'https://github.com/ggml-org/whisper.cpp/archive/refs/tags/{VERSIONS["whisper"]}.tar.gz',whisper_archive)
    unpack(whisper_archive,WORK)
    source=WORK/f'whisper.cpp-{VERSIONS["whisper"].lstrip("v")}'
    build=WORK/'whisper-build'
    run(['cmake','-S',source,'-B',build,'-DCMAKE_BUILD_TYPE=Release','-DCMAKE_OSX_ARCHITECTURES=arm64',
         '-DCMAKE_OSX_DEPLOYMENT_TARGET=14.0','-DBUILD_SHARED_LIBS=OFF','-DGGML_METAL=ON',
         '-DGGML_METAL_EMBED_LIBRARY=ON','-DGGML_OPENMP=OFF','-DWHISPER_BUILD_TESTS=OFF',
         '-DWHISPER_BUILD_EXAMPLES=ON','-DWHISPER_CURL=OFF'])
    run(['cmake','--build',build,'--config','Release','--target','whisper-cli','-j',jobs])
    (RUNTIME/'whisper').mkdir(exist_ok=True)
    shutil.copy2(build/'bin/whisper-cli',RUNTIME/'whisper/whisper-cli')
    shutil.copy2(source/'LICENSE',RUNTIME/'licenses/whisper-MIT.txt')
    # Preserve all runner libraries and Metal resources in the official archive.
    release=VERSIONS['ollama']
    with urllib.request.urlopen(f'https://api.github.com/repos/ollama/ollama/releases/tags/{release}',timeout=60) as r:info=json.load(r)
    asset=next(a for a in info['assets'] if a['name']=='ollama-darwin.tgz')
    digest=asset.get('digest','')
    archive=CACHE/f'ollama-{release}-darwin.tgz'
    manifest['sha256'][archive.name]=download(asset['browser_download_url'],archive,digest.removeprefix('sha256:') if digest.startswith('sha256:') else None)
    target=RUNTIME/'ollama'
    if target.exists():shutil.rmtree(target)
    unpack(archive,target)
    executables=[p for p in target.rglob('ollama') if p.is_file() and os.access(p,os.X_OK)]
    if len(executables)!=1:raise RuntimeError('Unexpected Ollama archive layout; found: '+str(executables))
    (RUNTIME/'layout.json').write_text(json.dumps({'ollama':str(executables[0].relative_to(RUNTIME))},indent=2))
    download(f'https://raw.githubusercontent.com/ollama/ollama/{release}/LICENSE',RUNTIME/'licenses/ollama-MIT.txt')
    download('https://huggingface.co/Qwen/Qwen3-8B/raw/main/LICENSE',RUNTIME/'licenses/Qwen3-Apache-2.0.txt')
    shutil.copy2(ROOT/'scripts/prepare-runtime.py',RUNTIME/'licenses/build-audio-tools.py')
    # Fail early if a bundled tool is the wrong architecture or cannot load.
    run([prefix/'bin/ffmpeg','-version']);run([RUNTIME/'whisper/whisper-cli','--help'])
    stamp.write_text(json.dumps(manifest,indent=2))
    # Preserve downloads and bundled source/license files; remove reproducible build intermediates.
    shutil.rmtree(WORK)

if __name__=='__main__':main()
