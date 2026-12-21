#!/usr/bin/env python3
"""Compile an editorial lesson into one clean visual track and an external SRT."""
import argparse,os,shutil,subprocess,sys,tempfile,json
from pathlib import Path
sys.dont_write_bytecode=True
from prepare import plan,export,require
from board import make_board
ROOT=Path(__file__).resolve().parents[1]

def find(name,env,hint):
    config=Path.home()/'.config/book-to-video/paths.json'
    custom=hint or os.getenv(env)
    known=None if custom or not config.is_file() else json.loads(config.read_text(encoding='utf-8')).get(env)
    default=Path.home()/'.local/share/book-to-video/runtime'/name
    roots=[Path(custom).expanduser()] if custom else ([Path(known).expanduser()] if known else [])+[default]
    for p in roots:
        cli=p/'node_modules/.bin'/name
        if cli.is_file() and os.access(cli,os.X_OK): return p.resolve()
    raise ValueError(f'找不到 {name}。请检查 {default} 或用 {env} 指定含 node_modules 的依赖目录。')

def run(args,cwd,log):
    with log.open('wb') as f:
        p=subprocess.run(list(map(str,args)),cwd=cwd,stdout=f,stderr=subprocess.STDOUT)
    if p.returncode: raise RuntimeError(str(log)+'\n'+log.read_text(errors='replace')[-1100:])

def render(t,out,r,h):
    src=out/'工程'; b=src/'board'; work=out/'渲染记录';work.mkdir()
    hdr=work/'pages.mp4'; body=work/'board.mp4'
    hf=h/'node_modules/.bin/hyperframes'
    print('HyperFrames 检查与渲染',flush=True)
    run([hf,'check'],b,work/'check.log')
    run([hf,'render','--quality','high','--workers','3','--fps','30','--output',body],b,work/'board.log')
    print('Remotion 生成各章页眉',flush=True)
    with tempfile.TemporaryDirectory(prefix='book-header-',dir=r) as temp:
        for f in ['Header.tsx','timeline.json']:shutil.copy2(src/f,temp)
        run([r/'node_modules/.bin/remotion','render',Path(temp)/'Header.tsx','Header',hdr,'--concurrency=2','--codec=h264','--crf=10','--image-format=png','--muted'],r,work/'header.log')
    n=t['frames']
    for f,count in [(hdr,len(t['scenes'])),(body,n)]:
        val=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=nb_frames','-of','csv=p=0',str(f)],text=True)
        require(int(val.strip())==count,f'中间帧数异常 {f} {val}')
    pts='0'
    for i,s in enumerate(t['scenes'][1:],1):pts=f"if(eq(N,{i}),{s['start']},{pts})"
    vf=f"[0:v]settb=1/30,setpts='{pts}',tpad=stop_mode=clone:stop={n},fps=30,trim=end_frame={n}[top];[top][1:v]vstack=inputs=2:shortest=1,pad=1920:1080:0:0:color=0xfbfbf3,format=yuv420p[v]"
    print('合成无声 MP4',flush=True)
    run(['ffmpeg','-v','error','-nostdin','-n','-threads','3','-i',hdr,'-threads','3','-i',body,'-filter_complex_threads','2','-filter_complex',vf,'-map','[v]','-an','-sn','-c:v','libx264','-threads','4','-preset','veryfast','-crf','15','-g','90','-r','30','-frames:v',n,'-movflags','+faststart',out/'无声板书.mp4'],work,work/'merge.log')
    from verify import verify
    verify(out)

def main():
    a=argparse.ArgumentParser()
    a.add_argument('lesson',type=Path)
    a.add_argument('--out',type=Path,required=True)
    a.add_argument('--preview',action='store_true')
    a.add_argument('--render',action='store_true')
    a.add_argument('--remotion-root');a.add_argument('--hf-root')
    opts=a.parse_args()
    d=json.loads(opts.lesson.read_text(encoding='utf-8-sig'))
    t=plan(d,opts.preview)
    out=opts.out.resolve();src=out/'工程'; b=src/'board'
    require(not out.exists(),'请选择新的输出目录，不覆盖已有版本')
    if opts.render:
        for cmd in ('ffmpeg','ffprobe','node'):require(shutil.which(cmd),cmd+' 未找到')
        r=find('remotion','BTV_REMOTION_ROOT',opts.remotion_root)
        h=find('hyperframes','BTV_HF_ROOT',opts.hf_root)
        dist=h/'node_modules/gsap/dist'
        for f in ['gsap.min.js','DrawSVGPlugin.min.js']:require((dist/f).is_file(),str(dist/f)+' 未找到')
    b.mkdir(parents=True)
    shutil.copyfile(opts.lesson,src/'lesson.json')
    for folder in ['assets','scripts']:
        shutil.copytree(ROOT/folder,src/folder,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    shutil.copyfile(ROOT/'assets/Header.tsx',src/'Header.tsx')
    export(d,t,out); make_board(t,b)
    print(t['hanzi'],'汉字，',t['frames']//30,'秒。',out,flush=True)
    if opts.render:
        for f in ['gsap.min.js','DrawSVGPlugin.min.js']:shutil.copy2(dist/f,b/f)
        render(t,out,r,h)
    else:print('仅生成分镜、SRT、时间轴和源文件。加 --render 生成视频。')
if __name__=='__main__':main()
