import cv2, numpy as np
def homography(src_path, dst_path, maxdim=1600):
    a=cv2.imread(src_path,0); b=cv2.imread(dst_path,0)
    sa=maxdim/max(a.shape); sb=maxdim/max(b.shape)
    a2=cv2.resize(a,None,fx=sa,fy=sa); b2=cv2.resize(b,None,fx=sb,fy=sb)
    sift=cv2.SIFT_create(8000)
    ka,da=sift.detectAndCompute(a2,None); kb,db=sift.detectAndCompute(b2,None)
    m=cv2.BFMatcher().knnMatch(da,db,k=2)
    g=[x for x,y in m if x.distance<0.7*y.distance]
    pa=np.float32([ka[x.queryIdx].pt for x in g])/sa; pb=np.float32([kb[x.trainIdx].pt for x in g])/sb
    H,mask=cv2.findHomography(pa,pb,cv2.RANSAC,8.0)
    return H,int(mask.sum()),len(g)
def tr(H,x,y):
    p=H@np.array([x,y,1.0]); return p[0]/p[2],p[1]/p[2]
