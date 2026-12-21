import sys,subprocess,json,re,math
from pathlib import Path
sys.dont_write_bytecode=True
from prepare import subtitles,require,dump,cn,plan

def verify(out):
    t=json.loads((out/'工程/timeline.json').read_text(encoding='utf-8'))
    n=t['frames']
    expected=plan(json.loads((out/'工程/lesson.json').read_text(encoding='utf-8-sig')),n==900)
    require(n in (900,5400) and t==expected,'工程和时间轴不符')
    movie=out/'无声板书.mp4'
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',movie]))['streams']
    require(len(streams)==1,'应仅有一个视频流')
    v=streams[0]
    require((v['codec_name'],v['width'],v['height'],v['avg_frame_rate'],int(v['nb_frames']))==('h264',1920,1080,'30/1',n) and abs(float(v['duration'])-n/30)<.001,'视频格式或时长异常')
    srt=(out/'字幕.srt').read_text(encoding='utf-8')
    require(srt==subtitles(t),'字幕和工程不符')
    parts=srt.strip().split('\n\n')
    end=0; plain=''
    for i,part in enumerate(parts):
        num,code,text=part.splitlines()
        def ms(a):
            h,m,s,f=map(int,re.split('[:,]',a));return ((h*60+m)*60+s)*1000+f
        a,b=map(ms,code.split(' --> '))
        require(int(num)==i+1 and end<=a<b<=n*1000/30,'字幕时间或序号异常')
        end=b;plain+=text
    draft=(out/'讲解词.txt').read_text(encoding='utf-8').replace('\n','')
    require((plain==draft if n==5400 else draft.startswith(plain)) and 660<=cn(draft)<=700,'讲解词与字幕不一致')
    # Decode every frame and test the blank caption strip, then build a visual review sheet.
    ff=['ffmpeg','-v','error','-xerror','-nostdin','-threads','3','-i',movie]
    raw=subprocess.check_output(ff+['-vf','crop=1920:160:0:904,scale=120:10:flags=area,format=gray','-f','rawvideo','-'])
    require(len(raw)==n*1200 and min(raw)>235 and max(raw)-min(raw)<=12,'字幕预留区有遮挡或帧数异常')
    idx=[max(s['start'],min(n,s['end'])-6) for s in t['scenes']]
    filt="select='"+'+'.join(f'eq(n,{x})' for x in idx)+"',scale=600:338,tile=2x"+str(math.ceil(len(idx)/2))+':padding=5:color=0xd2deda'
    pic=subprocess.check_output(ff+['-vf',filt,'-frames:v','1','-q:v','2','-f','image2pipe','-vcodec','mjpeg','-'])
    require(len(pic)>1000,'抽帧失败')
    (out/'板书总览.jpg').write_bytes(pic)
    info=dict(seconds=n/30,frames=n,size='1920x1080',fps=30,audio_tracks=0,subtitle_tracks=0,caption_zone_luma=[min(raw),max(raw)],hanzi_full_script=cn(draft),srt_cues=len(parts),sample_frames=idx,timing='按文本估时，未匹配剪映实声')
    dump(out/'验收.json',info)
    print(info)
if __name__=='__main__':verify(Path(sys.argv[1]).resolve())
