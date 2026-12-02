import subprocess,sys,io,numpy as np
from PIL import Image
def frames(path,n=10):
    out=subprocess.run(["ffmpeg","-v","error","-i",path,"-vf","fps=1,scale=320:-1","-f","image2pipe","-vcodec","png","-"],capture_output=True).stdout
    imgs=[];i=0
    while i<len(out):
        j=out.find(b"IEND",i)+8
        imgs.append(Image.open(io.BytesIO(out[i:j])).convert("RGB")); i=j
    return imgs
def score(path):
    s=[]
    for im in frames(path):
        h=np.asarray(im.convert("HSV")).astype(float); H=h[...,0]*360/255;S=h[...,1]/255;V=h[...,2]/255
        m=(H>62)&(H<100)&(S>0.55)&(V>0.72)
        s.append(m.mean())
    return float(np.mean(s)), float(np.max(s))
if __name__=="__main__":
    for p in sys.argv[1:]: print(p.split("/")[-1], "mean %.4f max %.4f"%score(p))
