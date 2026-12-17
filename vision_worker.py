"""Optional offline detector. Front survey and down-facing rack analysis are isolated."""
import argparse, json, os, time, http.client, hashlib
from pathlib import Path


def evidence(boxes, names, previous):
    """Class convention S01_on, S01_off, S01_open, S01_occluded."""
    states={'on':'疑似在架','off':'疑似离架','open':'疑似展开'}
    hits={}
    for box in boxes:
        label=names[int(box.cls.item())]
        unit,_,kind=label.partition('_')
        if unit not in ('S01','S02','S03'): continue
        hits.setdefault(unit,[]).append((kind,float(box.conf.item()),box.xyxy[0].tolist()))
    tracks={}
    result=[]
    for unit,items in hits.items():
        if len(items)!=1: continue
        kind,score,rect=items[0]
        if not .7<=score<=1 or kind not in states: continue
        prior,count=previous.get(unit,(None,0))
        count=count+1 if prior==kind else 1
        tracks[unit]=(kind,count)
        if count>=3:
            result.append(dict(unit=unit,station=int(unit[-1]),confidence=score,box=rect,
                               state=states[kind],occluded=False,label=kind))
    return tracks,result


def survey(boxes,names):
    # A front model's output is a candidate for human review, never a control signal.
    items=[]
    for box in boxes:
        score=float(box.conf.item())
        name=str(names[int(box.cls.item())]).strip()
        if not name or len(name)>40 or not .70<=score<=1:continue
        items.append(dict(label=name,confidence=score,box=box.xyxy[0].tolist()))
    return sorted(items,key=lambda item:-item['confidence'])[:8]


def main():
    p=argparse.ArgumentParser()
    p.add_argument('weights',type=Path)
    p.add_argument('data',type=Path)
    p.add_argument('--camera',choices=['front','down'],default='down')
    p.add_argument('--calibration',type=Path)
    args=p.parse_args()
    if not args.weights.is_file(): p.error('需要本地专用权重')
    if args.camera=='down' and not args.calibration:p.error('下视相机需要鱼眼标定文件')
    slot=0 if args.camera=='front' else 1
    name='front-vision' if slot==0 else 'vision'
    args.data.mkdir(parents=True,exist_ok=True)
    import cv2
    import numpy as np
    from ultralytics import YOLO
    if args.calibration:
        calibration=json.loads(args.calibration.read_text(encoding='utf8'))
        matrix=np.asarray(calibration['K'],dtype=float).reshape(3,3)
        distortion=np.asarray(calibration['D'],dtype=float).reshape(4,1)
    model=YOLO(str(args.weights))
    tracks={}
    last=None
    last_at=0
    while True:
        client=http.client.HTTPConnection('127.0.0.1',8766,timeout=.8)
        try:
            client.request('GET','/state')
            state=json.load(client.getresponse())
            age=state['frame_age_s'][slot]
            if state['video'][slot]!=2 or not state['units'][0].get('hb') or age is None or not 0<=age<2:
                raise ValueError('unknown')
            at=time.time()-age
            client.request('GET',f'/frame/{slot}')
            frame=client.getresponse().read()
            digest=hashlib.sha256(frame).hexdigest()
            if digest==last: continue
            if at-last_at>1: tracks={}
            img=cv2.imdecode(np.frombuffer(frame,dtype=np.uint8),cv2.IMREAD_COLOR)
            if img is None: raise ValueError('missing frame')
            corrected=cv2.fisheye.undistortImage(img,matrix,distortion,Knew=matrix) if args.calibration else img
            result=model.predict(corrected,verbose=False)[0]
            if slot==1:
                tracks,detections=evidence(result.boxes,result.names,tracks)
            else:
                detections=survey(result.boxes,result.names)
            last,last_at=digest,at
            payload=dict(camera=args.camera,at=at,frame_id=digest[:12],detections=detections)
            stage=args.data/f'{name}.tmp'
            stage.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf8')
            os.replace(stage,args.data/f'{name}.json')
        except (OSError,ValueError,KeyError,http.client.HTTPException):
            tracks={}
        finally:
            client.close()
            time.sleep(.1)

if __name__=='__main__':
    main()

