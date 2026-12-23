"""Align a clean board to measured speech. No account access or audio synthesis."""
from pathlib import Path
import argparse, json, re, shutil, subprocess as sp, tempfile, os, unicodedata
ROOT=Path(__file__).resolve().parents[1]
def check(ok,msg):
    if not ok: raise ValueError(msg)
def norm(s):return ''.join(c for c in s if c.isalnum())
def stamp(f):
    t=round(f*1000/30)
    return '%02d:%02d:%02d,%03d'%(t//3600000,t//60000%60,t//1000%60,t%1000)
def plan(a):
    blocks=re.split(r'\n\s*\n',a.srt.read_text(encoding='utf-8-sig').strip())
    lines=a.layout.read_text().strip().splitlines()
    times=a.words.read_text().strip().splitlines()
    check(len(blocks)==len(lines)==len(times),'SRT, layout and speech need matching rows')
    cues=[]; scenes=[]; total=round(a.duration*30)
    for i,(block,line,timing) in enumerate(zip(blocks,lines,times),1):
        row,first,words,last=timing.split('|')
        check(int(row)==i,f'bad row {i}')
        begin,end=map(float,(first,last))
        src=block.splitlines()
        h,m,s,ms,*_=map(int,re.findall(r'\d+',src[1]))
        scenes.append(dict(src=round((3600*h+60*m+s+ms/1000)*30),start=round(begin*30) if i>1 else 0))
        ref=norm(''.join(src[2:]))
        check(norm(line)==ref,f'line {i}: source differs from display {ref} / {norm(line)}')
        tokens=[w.rsplit(':',1) for w in words.split()]
        check(norm(''.join(t for t,_ in tokens)).lower()==ref.lower(),f'ASR mismatch line {i}: review pronunciation, correct word labels only in timing copy')
        starts={}
        j=0
        for token,t in tokens:
            starts[j]=round(float(t)*30);j+=len(norm(token))
        j=0
        for part in line.split('|'):
            match=re.fullmatch(r'([^\[\]]*)\[([^\[\]]+)\]([^\[\]]*)',part)
            check(match,f'keyword missing {i} {part}')
            before,key,after=match.groups(); text=before+key+after
            check(all(c.isalnum() or c==' ' for c in text),f'punctuation {i} {text}')
            check(len(text)<=26 and norm(key) and j in starts and j+len(norm(before)) in starts,f'split only at words: {i} {part}')
            start=starts[j]
            if cues: cues[-1]['end']=min(start,cues[-1]['end']+5) if cues[-1]['row']!=i else start
            mark=starts[j+len(norm(before))]
            cues.append(dict(row=i,text=text,key=key,offset=len(before),start=start,end=round(end*30),mark=mark,color='#2C52A6' if i<=a.blue_through else '#086A56'))
            j+=len(norm(text))
    cues[0]['start']=max(0,cues[0]['start']-4)
    for c in cues:
        check(23<=c['end']-c['start']<=108 and c['start']<=c['mark']<=c['end']-5 and c['end']<=total,str(c))
    check(scenes[0]['src']==0 and all(y['src']>x['src'] and y['start']>x['start'] for x,y in zip(scenes,scenes[1:])),'invalid scene order')
    return dict(cues=cues,scenes=scenes,frames=total)
def main():
    p=argparse.ArgumentParser()
    for k in ('srt','layout','words','out'):p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--duration',required=True,type=float);p.add_argument('--blue-through',type=int,default=3)
    p.add_argument('--video',type=Path)
    a=p.parse_args();data=plan(a);out=a.out.resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'plan.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
    (out/'字幕.srt').write_text('\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(data['cues'],1))+'\n')
    print(len(data['cues']),data['frames'],flush=True)
    if a.video: render(a.video.resolve(),out,data)
def probe(f):
    return json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_streams','-of','json',f]))['streams'][0]
def render(video,out,data):
    import sys
    sys.path.insert(0,str(ROOT/'scripts'))
    from build import find
    runtime=find('remotion','BTV_REMOTION_ROOT',None)
    v=probe(video); n=data['frames']
    check((v['width'],v['height'],v['avg_frame_rate'])==(1920,1080,'30/1'),'need 1080p 30fps')
    cap=out/'caption.mp4'
    with tempfile.TemporaryDirectory(dir=runtime) as tmp:
        src=Path(tmp)/'Speech.tsx'
        shutil.copy2(ROOT/'assets/Speech.tsx',src);shutil.copy2(out/'plan.json',tmp)
        with open(out/'render.log','w') as log:
            sp.run([runtime/'node_modules/.bin/remotion','render',src,'Speech',cap,'--concurrency=3','--codec=h264','--crf=11','--image-format=png','--muted'],cwd=runtime,stdout=log,stderr=sp.STDOUT,check=True)
    check(int(probe(cap)['nb_frames'])==n,'caption frames')
    def ff(*args):sp.run(['ffmpeg','-nostdin','-v','error','-n',*args],check=True)
    points=data['scenes']+[dict(src=int(v['nb_frames']),start=n)]
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        pieces=[]
        for i,(a,b) in enumerate(zip(points,points[1:])):
            count=b['start']-a['start']; length=b['src']-a['src']
            clip=Path(tmp)/f'{i}.mp4'
            filt=f'trim=end_frame={length},settb=1/90000,setpts=(PTS-STARTPTS)*{count}/{length},fps=30,tpad=stop_mode=clone:stop=6,trim=end_frame={count},setpts=N/(30*TB),crop=1920:888:0:0'
            ff('-ss',str(a['src']/30),'-i',video,'-vf',filt,'-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','12',clip)
            check(int(probe(clip)['nb_frames'])==count,f'bad scene {i+1}')
            pieces.append('file '+clip.name)
        playlist=Path(tmp)/'list.txt';playlist.write_text('\n'.join(pieces))
        final=out/'动态字幕画面.mp4'
        ff('-f','concat','-safe','1','-i',playlist,'-i',cap,'-filter_complex','[0:v]settb=1/30,setpts=N[top];[1:v]settb=1/30,setpts=N[sub];[top][sub]vstack=inputs=2:shortest=1,format=yuv420p[v]','-map','[v]','-an','-c:v','libx264','-crf','13','-preset','veryfast','-g','60','-movflags','+faststart',final)
        check(int(probe(final)['nb_frames'])==n,'final frames')
if __name__=='__main__':main()
