import json,struct,numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def load(path):
    b=open(path,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L]); o=20+L+8
    return j,b[o:]
def acc(j,bin_,i):
    a=j['accessors'][i]; bv=j['bufferViews'][a['bufferView']]; n=NC[a['type']]; dt=CT[a['componentType']]
    off=bv.get('byteOffset',0)+a.get('byteOffset',0); stride=bv.get('byteStride')
    isz=np.dtype(dt).itemsize
    if stride and stride!=n*isz:
        buf=np.frombuffer(bin_,np.uint8,count=stride*(a['count']-1)+n*isz,offset=off)
        raw=np.lib.stride_tricks.as_strided(buf,shape=(a['count'],n*isz),strides=(stride,1))
        arr=np.ascontiguousarray(raw).view(dt).reshape(a['count'],n)
    else: arr=np.frombuffer(bin_,dt,count=a['count']*n,offset=off).reshape(a['count'],n)
    if a.get('normalized') and dt!=np.float32: arr=arr.astype(np.float32)/np.iinfo(dt).max
    return arr.copy()
def qmat(q):
    x,y,z,w=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def local(n):
    M=np.eye(4)
    R=qmat(n.get('rotation',[0,0,0,1])); S=np.diag(n.get('scale',[1,1,1]))
    M[:3,:3]=R@S; M[:3,3]=n.get('translation',[0,0,0])
    if 'matrix' in n: M=np.array(n['matrix']).reshape(4,4).T
    return M
def worlds(j,overrides=None):
    nodes=j['nodes']; par={}
    for i,n in enumerate(nodes):
        for c in n.get('children',[]): par[c]=i
    W={}
    def w(i):
        if i in W: return W[i]
        L=overrides[i] if overrides and i in overrides else local(nodes[i])
        W[i]=(w(par[i])@L) if i in par else L; return W[i]
    for i in range(len(nodes)): w(i)
    return W,par
