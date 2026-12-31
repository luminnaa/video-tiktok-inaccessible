// Outils de dessin 2D : formes, courbes, lumière, membres articulés.
export const W=1080,H=1920;export const c=document.getElementById('o');c.width=W;c.height=H;export const X=c.getContext('2d');
export const TAU=Math.PI*2,sin=Math.sin,cos=Math.cos,abs=Math.abs,min=Math.min,max=Math.max,PI=Math.PI;
export const cl=(v,a=0,b=1)=>v<a?a:v>b?b:v,mix=(a,b,k)=>a+(b-a)*k,lin=(t,a,b)=>cl((t-a)/(b-a)),S=(t,a,b)=>{const k=lin(t,a,b);return k*k*(3-2*k)};
export const out=(t,a,b)=>1-(1-lin(t,a,b))**3,inn=(t,a,b)=>lin(t,a,b)**3,back=(t,a,b,s=1.9)=>{const k=lin(t,a,b)-1;return 1+(s+1)*k**3+s*k*k};
export const ressort=(t,a,f=5,q=6)=>t<a?0:1-Math.exp(-(t-a)*q)*cos((t-a)*f*TAU/2);
export const hz=n=>{const s=sin(n*127.1+3.7)*43758.5453;return s-Math.floor(s)};
export const hex=(a,b,k)=>{const p=s=>[1,3,5].map(i=>parseInt(s.slice(i,i+2),16)),A=p(a),B=p(b);return '#'+A.map((v,i)=>Math.round(mix(v,B[i],cl(k))).toString(16).padStart(2,'0')).join('')};
export const lg=(x0,y0,x1,y1,...s)=>{const g=X.createLinearGradient(x0,y0,x1,y1);s.forEach((q,i)=>Array.isArray(q)?g.addColorStop(q[0],q[1]):g.addColorStop(i/(s.length-1),q));return g};
export const rg=(x,y,r0,r1,...s)=>{const g=X.createRadialGradient(x,y,r0,x,y,r1);s.forEach((q,i)=>Array.isArray(q)?g.addColorStop(q[0],q[1]):g.addColorStop(i/(s.length-1),q));return g};
export const el=(x,y,rx,ry,f,rot=0)=>{X.beginPath();X.ellipse(x,y,max(0,rx),max(0,ry),rot,0,TAU);X.fillStyle=f;X.fill()};
export const rr=(x,y,w,h,r,f)=>{X.beginPath();X.roundRect(x,y,w,h,r);X.fillStyle=f;X.fill()};
export const po=(p,f)=>{X.beginPath();p.forEach((q,i)=>X[i?'lineTo':'moveTo'](q[0],q[1]));X.closePath();X.fillStyle=f;X.fill()};
export function chemin(p,ferme=true,k=.5){const n=p.length,g=i=>ferme?p[(i+n)%n]:p[cl(i,0,n-1)];X.beginPath();X.moveTo(p[0][0],p[0][1]);for(let i=0;i<(ferme?n:n-1);i++){const a=g(i-1),b=g(i),d=g(i+1),e=g(i+2),q=k/3;X.bezierCurveTo(b[0]+(d[0]-a[0])*q,b[1]+(d[1]-a[1])*q,d[0]-(e[0]-b[0])*q,d[1]-(e[1]-b[1])*q,d[0],d[1])}if(ferme)X.closePath()}
export const forme=(p,f,k=1)=>{chemin(p,true,k);X.fillStyle=f;X.fill()};
export const trait=(p,w,f,k=1)=>{chemin(p,false,k);X.lineWidth=w;X.lineCap=X.lineJoin='round';X.strokeStyle=f;X.stroke()};
export const lum=(x,y,r,col,a=1)=>{X.save();X.globalCompositeOperation='lighter';X.globalAlpha*=a;X.fillStyle=rg(x,y,0,r,[0,col],[.35,col+'66'],[1,col+'00']);X.fillRect(x-r,y-r,r*2,r*2);X.restore()};
export const dans=(fn,dessin)=>{X.save();fn();X.clip();dessin();X.restore()};
export const ici=(x,y,rot,sx,sy,fn)=>{X.save();X.translate(x,y);X.rotate(rot||0);X.scale(sx??1,sy??sx??1);fn();X.restore()};
export const cam=(x,y,z,r,fn)=>{X.save();X.translate(W/2,H/2);X.rotate(r||0);X.scale(z,z);X.translate(-x,-y);fn();X.restore()};
// bras ou jambe en deux segments ; pli>0 ou <0 choisit le côté du coude
export function membre(x0,y0,x1,y1,L,pli,w,f,w2=w){const d=Math.hypot(x1-x0,y1-y0),m=max(0,(L/2)**2-(d/2)**2)**.5*Math.sign(pli||1)*min(1,abs(pli||1)),mx=(x0+x1)/2-(y1-y0)/(d||1)*m,my=(y0+y1)/2+(x1-x0)/(d||1)*m;X.fillStyle=f;const n=18,pt=k=>[(1-k)**2*x0+2*k*(1-k)*(mx*2-(x0+x1)/2)+k*k*x1,(1-k)**2*y0+2*k*(1-k)*(my*2-(y0+y1)/2)+k*k*y1];for(let i=0;i<n;i++){const a=pt(i/n),b=pt((i+1)/n);X.beginPath();X.moveTo(...a);X.lineTo(...b);X.lineWidth=mix(w,w2,i/n);X.lineCap='round';X.strokeStyle=f;X.stroke()}return[mx,my]}
export const texte=(s,x,y,t,f,o={})=>{X.save();X.font=`${o.g||''} ${t}px ${o.p||'Anton'}`;X.textAlign=o.a||'center';X.textBaseline='middle';if(o.c){X.lineJoin='round';X.lineWidth=o.w||t*.2;X.strokeStyle=o.c;X.strokeText(s,x,y)}X.fillStyle=f;X.fillText(s,x,y);X.restore()};
