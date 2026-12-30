import * as THREE from 'three';
const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),Q=()=>new THREE.Quaternion();
const eul=(a)=>Q().setFromEuler(new THREE.Euler(...a));
const BASE=new URL('perso/',import.meta.url).href;const texL=new THREE.TextureLoader();
export const pending=[];
export const tex=(f,srgb=1)=>{const t=texL.load(BASE+f);pending.push(new Promise((r,j)=>{const k=setInterval(()=>{if(t.image&&t.image.complete){clearInterval(k);r()}},10)}));if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;t.wrapS=t.wrapT=THREE.RepeatWrapping;return t};
const NOISE=`float h3(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n3(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h3(i),h3(i+vec3(1,0,0)),f.x),mix(h3(i+vec3(0,1,0)),h3(i+vec3(1,1,0)),f.x),f.y),mix(mix(h3(i+vec3(0,0,1)),h3(i+vec3(1,0,1)),f.x),mix(h3(i+vec3(0,1,1)),h3(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fb(vec3 p){return n3(p)*.5+n3(p*2.1)*.27+n3(p*4.3)*.15+n3(p*9.)*.08;}`;
// peau peinte une seule fois dans une texture
function bakeSkin(renderer,geo,o){
  const rt=new THREE.WebGLRenderTarget(2048,2048,{generateMipmaps:true,minFilter:THREE.LinearMipmapLinearFilter,colorSpace:THREE.SRGBColorSpace,anisotropy:4});
  const c=x=>new THREE.Color(x);
  const m=new THREE.ShaderMaterial({side:2,uniforms:{base:{value:c(o.peau)},red:{value:c(o.rouge)},lips:{value:c(o.levres)},hair:{value:c(o.poil)},stub:{value:o.barbe||0},old:{value:o.age||0},blush:{value:o.joues||.5},scalp:{value:o.crane||0}},
   vertexShader:'attribute vec3 ref;attribute vec2 mk;varying vec3 r;varying vec2 k;varying vec3 nn;uniform vec2 off;void main(){r=ref;k=mk;nn=normal;gl_Position=vec4(uv*2.-1.,0.,1.);}',
   fragmentShader:NOISE+`varying vec3 r;varying vec2 k;varying vec3 nn;uniform vec3 base,red,lips,hair;uniform float stub,old,blush,scalp;
   float g(vec3 c,vec3 s){vec3 d=(r-c)/s;return exp(-dot(d,d));}
   void main(){vec3 a=vec3(abs(r.x),r.yz);float n=fb(r*3.),f=n3(r*38.),p=n3(r*85.);
   vec3 q=base*(.93+.14*n);vec3 A=r;
   #define G(c,s) exp(-dot((a-c)/(s),(a-c)/(s)))
   float bl=G(vec3(.42,6.88,1.15),vec3(.3,.24,.6))*.75+G(vec3(0.,6.86,1.6),vec3(.2,.17,.35))*.9+G(vec3(.78,7.05,.1),vec3(.14,.4,.4))*.7;
   q=mix(q,red,clamp(bl*blush*(.65+.7*n),0.,.75));
   float eye=G(vec3(.31,7.2,1.2),vec3(.23,.13,.5));q=mix(q,q*vec3(.80,.66,.66),eye*(.45+.35*old));
   q*=1.-.12*old*smoothstep(.55,.7,n3(r*vec3(3.,14.,3.)))*step(6.,r.y);
   q=mix(q,q*vec3(.72,.55,.45),smoothstep(.80,.86,n3(r*11.))*(.18+.4*old));
   float L=smoothstep(.25,.75,k.x);q=mix(q,lips*(.88+.24*n3(r*vec3(60.,12.,12.))),L*.72);
   float inn=smoothstep(-.25,-.7,k.x);q=mix(q,vec3(.16,.03,.03),inn);L=max(L*(1.-inn),0.);float b=smoothstep(.2,.8,k.y)*(1.-L);q=mix(q,mix(q,hair,.55),b*stub*(.55+.45*smoothstep(.35,.7,p)));
   float top=smoothstep(8.02,8.2,r.y-.28*max(r.z,0.)+.25*max(-r.z,0.));q=mix(q,mix(q,hair,.8),top*scalp*(.6+.4*p));
   q*=.955+.09*f*p+.02;gl_FragColor=vec4(q,1.);}`});
  const s=new THREE.Scene(),me=new THREE.Mesh(geo,m);me.frustumCulled=false;s.add(me);
  const l=new THREE.LineSegments(new THREE.WireframeGeometry(geo),m);
  const cc=renderer.getClearColor(new THREE.Color()).clone(),tm=renderer.toneMapping;renderer.toneMapping=THREE.NoToneMapping;
  renderer.setRenderTarget(rt);renderer.setClearColor(c(o.peau),1);renderer.clear();renderer.render(s,new THREE.Camera());renderer.setRenderTarget(null);renderer.setClearColor(cc,1);renderer.toneMapping=tm;
  return rt.texture;
}
export function skinShade(m,w=[.38,.14,.08]){m.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <lights_physical_pars_fragment>',THREE.ShaderChunk.lights_physical_pars_fragment.replace('vec3 irradiance = dotNL * directLight.color;',`vec3 sw=vec3(${w.map(x=>x.toFixed(3))});vec3 irradiance = clamp((dot(geometryNormal,directLight.direction)+sw)/(1.+sw),0.,1.) * directLight.color;`));};m.customProgramCacheKey=()=>'skin'+w;return m}
function eyeTex(col){const c=document.createElement('canvas');c.width=512;c.height=512;const x=c.getContext('2d');x.fillStyle='#efe9e4';x.fillRect(0,0,512,512);
  // v=1 (haut du canvas) = pupille
  const R=n=>{let s=Math.sin(n*127.1)*43758.5;return s-Math.floor(s)};
  let g=x.createLinearGradient(0,60,0,256);g.addColorStop(0,'rgba(200,120,110,0)');g.addColorStop(1,'rgba(200,110,100,.55)');x.fillStyle=g;x.fillRect(0,60,512,452);
  const C=new THREE.Color(col),k=(m)=>'#'+C.clone().multiplyScalar(m).getHexString();
  x.fillStyle=k(.35);x.fillRect(0,0,512,85);g=x.createLinearGradient(0,30,0,80);g.addColorStop(0,k(1.25));g.addColorStop(1,k(.7));x.fillStyle=g;x.fillRect(0,0,512,78);
  for(let i=0;i<420;i++){x.fillStyle=R(i)>.5?k(1.9):k(.45);x.globalAlpha=.35;x.fillRect(R(i+9)*512,30+R(i+3)*20,1.5,18+R(i+5)*26)}x.globalAlpha=1;
  x.fillStyle='#050404';x.fillRect(0,0,512,33);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t}
export class Perso{
  static async load(renderer,name,o){const [j,b]=await Promise.all([fetch(BASE+`${name}.json`).then(r=>r.json()),fetch(BASE+`${name}.bin`).then(r=>r.arrayBuffer())]);return new Perso(renderer,j,b,o)}
  constructor(renderer,j,b,o){
    this.g=new THREE.Group();this.B={};this.rest={};this.tail={};const bones=j.os.map(([n,p,h,t])=>{const x=new THREE.Bone();x.name=n;this.B[n]=x;this.rest[n]=V(...h);this.tail[n]=V(...t);return x});
    j.os.forEach(([n,p,h],i)=>{const x=bones[i];x.position.copy(this.rest[n]);if(p>=0){x.position.sub(this.rest[j.os[p][0]]);bones[p].add(x)}else this.g.add(x)});
    this.bones=bones;this.p0=bones.map(x=>x.position.clone());
    const sk=this.sk=new THREE.Skeleton(bones,j.os.map(([n,p,h])=>new THREE.Matrix4().makeTranslation(-h[0],-h[1],-h[2])));
    const at=(C,off,n,s)=>new THREE.BufferAttribute(new C(b,off,n*s),s);this.m={};this.faces=[];
    for(const m of j.mailles){
      const G=new THREE.BufferGeometry();G.setAttribute('position',at(Float32Array,m.pos,m.n,3));G.setAttribute('normal',at(Float32Array,m.nor,m.n,3));G.setAttribute('uv',at(Float32Array,m.uv,m.n,2));G.setAttribute('skinIndex',at(Uint16Array,m.si,m.n,4));G.setAttribute('skinWeight',at(Float32Array,m.sw,m.n,4));G.setIndex(at(Uint32Array,m.idx,m.i,1));
      let mat;
      if(m.nom=='corps'){const k=new Float32Array(b,m.mask,m.n*5),r=new Float32Array(m.n*3),q=new Float32Array(m.n*2);for(let i=0;i<m.n;i++){r.set(k.subarray(i*5,i*5+3),i*3);q.set(k.subarray(i*5+3,i*5+5),i*2)}
        G.setAttribute('ref',new THREE.BufferAttribute(r,3));G.setAttribute('mk',new THREE.BufferAttribute(q,2));
        mat=skinShade(new THREE.MeshStandardMaterial({map:bakeSkin(renderer,G,o.skin),roughness:o.skin.brille||.52}));}
      else if(m.nom=='dents')mat=new THREE.MeshStandardMaterial({color:'#efe6d6',roughness:.35,side:2});else mat=o.mat(m.nom,m.tex||[]);
      const K=Object.keys(m.morph);if(K.length){G.morphTargetsRelative=true;G.morphAttributes.position=K.map(k=>at(Float32Array,m.morph[k][0],m.n,3));G.morphAttributes.normal=K.map(k=>at(Float32Array,m.morph[k][1],m.n,3))}
      const s=new THREE.SkinnedMesh(G,mat);s.bind(sk,new THREE.Matrix4());s.frustumCulled=false;s.castShadow=m.nom!='eyebrows';s.receiveShadow=true;this.g.add(s);this.m[m.nom+(this.m[m.nom]?'2':'')]=s;if(K.length){s.K=K;this.faces.push(s)}
    }
    this.eyes=['l','r'].map(s=>{const [c,r]=j.yeux[s],e=new THREE.Mesh(new THREE.SphereGeometry(1,32,32).rotateX(Math.PI/2),new THREE.MeshPhongMaterial({map:eyeTex(o.yeux||'#5a3a22'),specular:'#ffffff',shininess:260}));e.scale.set(r[2],r[2],r[2]).multiplyScalar(.985);e.position.set(...c).sub(this.rest.head);const w=new THREE.Group();this.B.head.add(e);return e});
    this.eyeC=V(...j.yeux.l[0]).add(V(...j.yeux.r[0])).multiplyScalar(.5);
  }
  reset(){this.bones.forEach((x,i)=>{x.position.copy(this.p0[i]);x.quaternion.identity();x.scale.set(1,1,1)});this.g.position.set(0,0,0);this.g.rotation.set(0,0,0);this.g.scale.set(1,1,1);this.g.visible=true;this.face({});this.look(0,0)}
  rot(n,x=0,y=0,z=0){this.B[n].quaternion.multiply(eul([x,y,z]))}
  spine(x=0,y=0,z=0){for(const n of['spine04','spine03','spine02','spine01'])this.rot(n,x/4,y/4,z/4)}
  head(x=0,y=0,z=0){this.rot('neck01',x*.25,y*.25,z*.25);this.rot('neck02',x*.2,y*.2,z*.2);this.rot('head',x*.55,y*.55,z*.55)}
  look(x,y){for(const e of this.eyes)e.rotation.set(-y,x,0)}
  face(f){for(const s of this.faces)s.K.forEach((k,i)=>s.morphTargetInfluences[i]=f[k]||0)}
  // cinématique inverse : cible en coordonnées du personnage
  gq(b){const q=Q();b.getWorldQuaternion(q);const r=Q();this.g.getWorldQuaternion(r);return r.invert().multiply(q)}
  gp(b){const p=V();b.getWorldPosition(p);return this.g.worldToLocal(p)}
  limb(a,b,c,T,pole,back){
    this.g.updateMatrixWorld(true);const A=this.gp(this.B[a]),r1=this.rest[b].clone().sub(this.rest[a]),r2=this.rest[c].clone().sub(this.rest[b]),l1=r1.length(),l2=r2.length();
    const d=T.clone().sub(A);let L=Math.min(d.length(),(l1+l2)*.998);d.normalize();const x=(l1*l1-l2*l2+L*L)/(2*L),h=Math.sqrt(Math.max(0,l1*l1-x*x));
    const po=pole.clone().addScaledVector(d,-pole.dot(d)).normalize();const E=A.clone().addScaledVector(d,x).addScaledVector(po,h),W=A.clone().addScaledVector(d,L);
    const u=E.clone().sub(A).normalize(),v=W.clone().sub(E).normalize(),n=V().crossVectors(d,po).negate().normalize();
    const basis=(dir,nn)=>{const z=nn.clone().addScaledVector(dir,-nn.dot(dir)).normalize();return new THREE.Matrix4().makeBasis(dir,z,V().crossVectors(dir,z))};
    const f=V(0,0,back?-1:1),n0=V().crossVectors(r1.clone().normalize(),f).normalize();
    const set=(bn,rd,wd)=>{const R=basis(wd,n).multiply(basis(rd.clone().normalize(),n0).transpose()),q=Q().setFromRotationMatrix(R),p=this.gq(this.B[bn].parent);this.B[bn].quaternion.copy(p.invert().multiply(q));this.g.updateMatrixWorld(true)};
    set(a,r1,u);set(b,r2,v);
  }
  hand(s,T,pole,curl=.35,wr=[0,0,0]){const S=s=='L'?1:-1;this.limb('upperarm01.'+s,'lowerarm01.'+s,'wrist.'+s,V(...T),V(...(pole||[S*.6,-1,-.5])));this.rot('wrist.'+s,...wr);this.curl(s,curl)}
  curl(s,c){const S=s=='L'?1:-1,d=this.rest['finger3-2.'+s].clone().sub(this.rest['finger3-1.'+s]).normalize(),ac=this.rest['finger5-1.'+s].clone().sub(this.rest['finger2-1.'+s]).normalize();let p=V().crossVectors(ac,d);if(p.dot(V(-S,-1,0))<0)p.negate();const ax=V().crossVectors(d,p).normalize();
    for(let f=2;f<6;f++)for(let k=1;k<4;k++)this.B[`finger${f}-${k}.${s}`].quaternion.setFromAxisAngle(ax,c*(k==2?1.2:.9));for(let k=2;k<4;k++)this.B[`finger1-${k}.${s}`].quaternion.setFromAxisAngle(ax,c*.6)}
  foot(s,T,pole,rot=[0,0,0]){const S=s=='L'?1:-1;this.limb('upperleg01.'+s,'lowerleg01.'+s,'foot.'+s,V(...T),V(...(pole||[S*.12,0,1])),1);this.g.updateMatrixWorld(true);const p=this.gq(this.B['lowerleg02.'+s]);this.B['foot.'+s].quaternion.copy(p.invert().multiply(eul(rot)))}
  root(x,y,z,r=[0,0,0]){const b=this.B.root;b.position.set(this.p0[0].x+x,this.p0[0].y+y,this.p0[0].z+z);b.quaternion.copy(eul(r))}
}
