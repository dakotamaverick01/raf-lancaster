import os,sys; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, glbio, json, struct, cv2, copy
from scipy.spatial import cKDTree
W=os.environ.get('W7_WORK','/home/claude/work/').rstrip('/')+'/'; out=sys.argv[1]; S=0.974790
j,b=glbio.load(W+'rig_plain.glb'); fit=np.load(W+'fit.npz'); nodes=copy.deepcopy(j['nodes'])
name={n.get('name'):i for i,n in enumerate(nodes)}
for i,t in zip(fit['rest_idx'],fit['rest_tr']): nodes[int(i)]['translation']=[float(x) for x in t]
joints=[int(x) for x in fit['joints']]; spine3=joints.index(name['spine_03'])
bufs=[]; views=[]; accs=[]
def add(arr,target=None,typ=None,ct=None,minmax=False):
    arr=np.ascontiguousarray(arr); off=sum(len(x) for x in bufs); raw=arr.tobytes(); pad=(-len(raw))%4
    bufs.append(raw+b'\0'*pad); v={'buffer':0,'byteOffset':off,'byteLength':len(raw)}
    if target: v['target']=target
    views.append(v)
    if typ is None: return len(views)-1
    a={'bufferView':len(views)-1,'componentType':ct,'count':len(arr),'type':typ}
    if minmax: a['min']=arr.min(0).tolist(); a['max']=arr.max(0).tolist()
    accs.append(a); return len(accs)-1
def img(path,q,size=None):
    a=cv2.imread(path,cv2.IMREAD_COLOR)
    if size and a.shape[0]!=size: a=cv2.resize(a,(size,size),interpolation=cv2.INTER_AREA)
    ok,e=cv2.imencode('.jpg',a,[cv2.IMWRITE_JPEG_QUALITY,q]); return add(np.frombuffer(e.tobytes(),np.uint8))
def load_mesh(path,xf):
    k,bb=glbio.load(path); p=k['meshes'][0]['primitives'][0]
    P=xf(glbio.acc(k,bb,p['attributes']['POSITION'])); N=glbio.acc(k,bb,p['attributes']['NORMAL']); UV=glbio.acc(k,bb,p['attributes']['TEXCOORD_0'])
    I=glbio.acc(k,bb,p['indices']).ravel().astype(np.uint32); return P.astype(np.float32),N.astype(np.float32),UV.astype(np.float32),I
man_xf=lambda P:(P-[0,-0.952,0])*S+[0,-0.48,0]
# chute: outer face to the back (rotate 180 about Y), 0.50 m tall, on the back
CS=0.50/1.85; CY=0.77; CZ=-0.17-0.43*CS+0.02
def chute_xf(P): Q=P*CS; Q[:,0]*=-1; Q[:,2]*=-1; return Q+[0,CY,CZ]
def chute_nxf(N): N=N.copy(); N[:,0]*=-1; N[:,2]*=-1; return N
wn=np.load(W+'w_near.npz')
def prim(P,N,UV,I,Jt,Wt,mat):
    return {'attributes':{'POSITION':add(P,34962,'VEC3',5126,True),'NORMAL':add(N,34962,'VEC3',5126),'TEXCOORD_0':add(UV,34962,'VEC2',5126),
            'JOINTS_0':add(Jt.astype(np.uint16),34962,'VEC4',5123),'WEIGHTS_0':add(Wt.astype(np.float32),34962,'VEC4',5126)},
            'indices':add(I,34963,'SCALAR',5125),'material':mat}
def rigid(n): Jt=np.zeros((n,4),np.uint16); Jt[:,0]=spine3; Wt=np.zeros((n,4),np.float32); Wt[:,0]=1; return Jt,Wt
names_=[j['nodes'][k]['name'] for k in joints]
def grp_(n):
    if n.split('_')[0] in ('lowerarm','hand'): return 2
    if n.split('_')[0] in ('pelvis','spine','thigh','calf'): return 1
    return 0
G_=np.array([grp_(n) for n in names_])
def drop_bridges(I,Jt,Wt):
    # triangles joining forearm/hand to the trunk (fused where Meshy's arm touched his side) tear into strips
    armw=(Wt*(G_[Jt.astype(int)]==2)).sum(1); trw=(Wt*(G_[Jt.astype(int)]==1)).sum(1)
    t=I.reshape(-1,3); a=armw[t]; b=trw[t]
    bad=((a>0.5).any(1)&(b>0.5).any(1))
    print('  dropped bridge tris',int(bad.sum())); return t[~bad].ravel()
def drop_stretch(P,I,Jt,Wt):
    # session 29: test pose with both upper arms raised 100 deg; triangles that join forearm/hand skin to something that
    # stays behind (hip, pouch) and stretch > 2.5x are fused bridges that hang as flaps in hooked/helmet clips
    if 'Abind' not in fit.files: return I
    A=fit['Abind']; ix={n:i for i,n in enumerate(names_)}; Mk=np.tile(np.eye(4),(len(names_),1,1))
    for s,sg in (('l',1),('r',-1)):
        sh=A[ix['upperarm_'+s]][:3,3]; c,sn=np.cos(np.radians(100)),sg*np.sin(np.radians(100))
        M=np.eye(4); M[:2,:2]=[[c,-sn],[sn,c]]; T=np.eye(4); T[:3,3]=sh; Ti=np.eye(4); Ti[:3,3]=-sh; M=T@M@Ti
        for n in names_:
            if n.endswith('_'+s) and n.split('_')[0] in ('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb'): Mk[ix[n]]=M
    J=Jt.astype(int); Pp=np.zeros_like(P,dtype=np.float64); Ph=np.c_[P,np.ones(len(P))]
    for c in range(4): Pp+=Wt[:,c,None]*np.einsum('nij,nj->ni',Mk[J[:,c]],Ph)[:,:3]
    t=I.reshape(-1,3)
    def el(X): q=X[t]; return np.max([np.linalg.norm(q[:,a]-q[:,b],axis=1) for a,b in ((0,1),(1,2),(2,0))],0)
    st=el(Pp)/np.maximum(el(P),1e-4); fw=(Wt*(G_[J]==2)).sum(1)[t]
    bad=(st>2.5)&(fw.max(1)>0.5)&(fw.min(1)<0.2)
    print('  dropped stretch tris',int(bad.sum())); return t[~bad].ravel()
meshes=[]
for lvl,(mf,cf) in {'near':('m2_near.glb',None),'far':('m2_far.glb',None)}.items():
    P,N,UV,I=load_mesh(W+mf,man_xf)
    if lvl=='near': Jt,Wt=wn['J'],wn['W']
    else: _,nn=cKDTree(wn['Q']).query(P,k=1); Jt,Wt=wn['J'][nn],wn['W'][nn]
    I=drop_bridges(I,Jt,Wt); I=drop_stretch(P,I,Jt,Wt)
    # A-space (fitted long arms) -> R-space (rig's arm lengths): linear blend of per-bone deformations
    Dm=np.einsum('nc,ncij->nij',Wt,fit['D'][Jt.astype(int)])
    P=(np.einsum('nij,nj->ni',Dm[:,:3,:3],P)+Dm[:,:3,3]).astype(np.float32)
    N=np.einsum('nij,nj->ni',np.linalg.inv(Dm[:,:3,:3]).transpose(0,2,1),N); N=(N/np.linalg.norm(N,axis=1,keepdims=True)).astype(np.float32)
    if lvl=='near': MASKSRC=(UV.copy(),I.copy(),Jt.copy(),Wt.copy())
    p1=prim(P,N,UV.astype(np.float32),I.astype(np.uint32),Jt,Wt,0)
    meshes.append({'name':f'man_{lvl}_mesh','primitives':[p1]})
    print(lvl,'tris man',len(I)//3)
ibm=add(fit['IBMnew'].transpose(0,2,1).reshape(-1,16).astype(np.float32),None,'MAT4',5126)
def atlas(man,chute,flat):
    return cv2.resize(cv2.imread(man),(2048,2048),interpolation=cv2.INTER_AREA)
def skin_mask():
    # B channel of the rough map (glTF metalness, unused: the game sets metalness 0): 255 = face skin, 128 = hand skin
    UV,I,Jt,Wt=MASKSRC; dom=np.array([names_[k] for k in Jt[:,0].astype(int)])
    reg=np.where(np.isin(dom,['Head','neck_01','spine_03']),1,np.where(np.char.startswith(dom.astype(str),'hand_'),2,0))
    R=np.zeros((2048,2048),np.uint8); t=I.reshape(-1,3)
    for code in (1,2):
        sel=t[(reg[t]==code).sum(1)>=2]
        cv2.fillPoly(R,list(np.round(UV[sel]*2048*16).astype(np.int32)),code,lineType=cv2.LINE_8,shift=4)
    c=cv2.imread(W+'tex2k_0.png').astype(int); b,g,r=c[...,0],c[...,1],c[...,2]
    skin=(r-g>30)&(r>105)&(g-b<45)&(b>40)
    m=np.zeros((2048,2048),np.uint8); m[(R==1)&skin]=255; m[(R==2)&skin]=128
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)); m=cv2.dilate(m,np.ones((3,3),np.uint8))
    cv2.imwrite(W+'skin_mask.png',m); print('mask face px',int((m==255).sum()),'hand px',int((m==128).sum())); return m
images=[]
for (m_,c_,flat) in [(W+'tex2k_0.png',W+'chute_tex1k_0.png',(60,90,100)),(W+'tex2k_1.png',W+'chute_tex1k_1.png',(0,230,0)),(W+'m2_nrm.png',W+'c2_nrm.png',(255,128,128))]:
    A_=atlas(m_,c_,flat)
    if 'tex2k_1' in m_: A_[:,:,0]=skin_mask()
    ok,e=cv2.imencode('.png',A_); images.append({'bufferView':add(np.frombuffer(e.tobytes(),np.uint8)),'mimeType':'image/png'})
def mat(nm,o): return {'name':nm,'pbrMetallicRoughness':{'baseColorTexture':{'index':o},'metallicRoughnessTexture':{'index':o+1},'metallicFactor':1,'roughnessFactor':1},'normalTexture':{'index':o+2}}
for i,n in enumerate(nodes):
    if n.get('name')=='man_near': n['mesh']=0
    if n.get('name')=='man_far': n['mesh']=1
G={'asset':{'version':'2.0','generator':'raf-lancaster crew_rig'},'scene':0,'scenes':[{'nodes':[name['w7_rig']]}],'nodes':nodes,
   'meshes':meshes,'skins':[{'joints':joints,'inverseBindMatrices':ibm}],'materials':[mat('meshy_man',0)],
   'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'textures':[{'sampler':0,'source':i} for i in range(3)],
   'images':images,'accessors':accs,'bufferViews':views}
binb=b''.join(bufs); G['buffers']=[{'byteLength':len(binb)}]
js=json.dumps(G,separators=(',',':')).encode(); js+=b' '*((-len(js))%4)
open(out,'wb').write(struct.pack('<III',0x46546C67,2,12+8+len(js)+8+len(binb))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(binb),0x004E4942)+binb)
print('wrote',out,len(binb)>>10,'KB')
