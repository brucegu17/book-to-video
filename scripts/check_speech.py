"""Check every caption against the rendered yellow stroke on the board."""
from pathlib import Path
import sys, subprocess as sp,json
from speech import probe,check,stamp
def verify(out):
    p=json.loads((out/'plan.json').read_text());v=out/'动态字幕画面.mp4'
    meta=probe(v); n=p['frames']; cc=p['cues']
    check((meta['width'],meta['height'],meta['avg_frame_rate'],int(meta['nb_frames']))==(1920,1080,'30/1',n),'unexpected video format')
    wanted='\n\n'.join(f"{i}\n{stamp(c['start'])} --> {stamp(c['end'])}\n{c['text']}" for i,c in enumerate(cc,1))
    check(wanted==(out/'字幕.srt').read_text().strip(),'SRT mismatch')
    mask='crop=1920:192:0:888,scale=480:48,format=yuv444p,extractplanes=u'
    pixels=sp.check_output(['ffmpeg','-v','error','-xerror','-i',v,'-vf',mask,'-pix_fmt','gray','-f','rawvideo','-'])
    # The stroke is yellow. Its U chroma is much lower than green, navy or ivory.
    stride=480*48
    threshold=bytes(int(x<104) for x in range(256))
    raw=[pixels[i:i+stride].translate(threshold).count(1) for i in range(0,len(pixels),stride)]
    check(len(raw)==n,'incomplete decode')
    missing=[];duration=[]
    for i,c in enumerate(cc):
        a,b,m=c['start'],c['end'],c['mark']
        check(all(x.isalnum() or x==' ' for x in c['text']) and c['key'] in c['text'] and a<=m<b and (not i or cc[i-1]['end']<=a),'bad cue')
        duration.append(b-a)
        if max(raw[m:b])<20 or max(raw[a:max(a,m-3)],default=0)>12:missing.append(i+1)
    result=dict(frames=n,seconds=n/30,scenes=len(p['scenes']),screens=len(cc),minSeconds=min(duration)/30,maxSeconds=max(duration)/30,review=missing)
    print(result);check(not missing,'inspect flagged highlights')
if __name__=='__main__':verify(Path(sys.argv[1]))
