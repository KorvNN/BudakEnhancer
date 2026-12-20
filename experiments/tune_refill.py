"""refill_dct eşik sırasını (başlangıç, tur, bitiş) ayar setinde karşılaştırır."""
from multiprocessing import Pool

import numpy as np

from common import calib_images, psnr, rng_for
from budak.analysis import analyse,fill_from_healthy
from budak.filters import _refill_dct,ALL
from budak.noise import salt_pepper
V=[(60,15,4),(40,15,2),(60,15,2),(60,15,1),(40,25,2),(60,25,2)]
def job(a):
    n,im,p=a; y=salt_pepper(im,p,rng_for('calib',n,'sp',p,0)); m,s=analyse(y); x=fill_from_healthy(y,~m)
    q=lambda z: psnr(im,np.clip(np.rint(z),0,255))
    return p,[q(x),q(ALL['filled_median'](x,x,m,0)),q(ALL['filled_bilateral'](x,x,m,0))]+[q(_refill_dct(*v)(x,x,m,0.)) for v in V]
if __name__=='__main__':
    with Pool(8) as P: R=P.map(job,[(n,i,p) for p in(.05,.3,.7,.9) for n,i in calib_images().items()],chunksize=1)
    print('p | doldurma median bilateral |',*V)
    for p in(.05,.3,.7,.9): print(p,'|',*np.round(np.mean([np.minimum(r,60) for q,r in R if q==p],0),2))
