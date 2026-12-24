import sys,time,cv2,numpy as np,onnxruntime as ort,os
model,out,thr=sys.argv[1],sys.argv[2],int(sys.argv[3]); fr=[int(x) for x in sys.argv[4].split(',')] if ',' in sys.argv[4] else list(range(*map(int,sys.argv[4].split(':'))))
os.makedirs(out,exist_ok=True); so=ort.SessionOptions(); so.intra_op_num_threads=thr; so.enable_cpu_mem_arena=False; so.enable_mem_pattern=False
s=ort.InferenceSession(model,so,providers=['CPUExecutionProvider']); n=s.get_inputs()[0].name
bi='BiRef' in model
for f in fr:
    p=f'{out}/{f:04d}.png'
    if os.path.exists(p): continue
    t=time.time(); im=cv2.imread(f'src/{f:04d}.png')[:,:,::-1]; H,W=im.shape[:2]
    x=cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA).astype(np.float32)/255
    x=(x-[.485,.456,.406])/[.229,.224,.225] if bi else x-.5
    y=s.run(None,{n:x.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze()
    if bi: y=1/(1+np.exp(-y))
    else: y=(y-y.min())/(y.max()-y.min())
    cv2.imwrite(p,(cv2.resize(y,(W,H),interpolation=cv2.INTER_CUBIC).clip(0,1)*255).astype(np.uint8)); print(f,round(time.time()-t,2),flush=True)
