import * as THREE from 'three';import {tex} from './perso.js';
const std=o=>new THREE.MeshStandardMaterial({side:2,roughness:.85,...o});
// teinte la laine d'origine sans perdre ses mailles
const tint=(f,col,extra='')=>{const m=std({map:tex(f),color:'#fff'});const c=new THREE.Color(col);m.onBeforeCompile=s=>{s.uniforms.tc={value:c};s.vertexShader='varying vec3 vR;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvR=position;');s.fragmentShader='varying vec3 vR;uniform vec3 tc;\n'+s.fragmentShader.replace('#include <map_fragment>',`vec4 tx=texture2D(map,vMapUv);float lu=dot(tx.rgb,vec3(.3,.6,.1));vec3 C=tc;${extra} diffuseColor.rgb=C*clamp(lu*GAIN,.25,1.5);`)};m.customProgramCacheKey=()=>f+col+extra;return m};
const T=(f,c,g,e)=>{const m=tint(f,c,e);const o=m.onBeforeCompile;m.onBeforeCompile=s=>{o(s);s.fragmentShader=s.fragmentShader.replace('GAIN',g.toFixed(2))};return m};
// motif jacquard de pull de Noël
const NOEL=`{float ax=abs(vR.x);float t=ax>.235?1.30+(ax-.235)*-1.15-(1.36-vR.y)*0.:vR.y;float u=ax>.235?atan(vR.z,vR.y-1.5+ax*.9)*.09:vR.x;
float y=t*46.;float b=mod(y,14.);float X=u*46.;vec2 c=vec2(abs(fract(X/6.)-.5)*6.,b);
float w=0.;if(b<1.)w=1.;if(b>12.&&b<13.)w=1.;if(b>2.&&b<5.)w=step(abs(b-2.+c.x-3.),.6)+step(b-2.,.9)*step(1.,mod(X,2.));if(b>6.&&b<11.)w=step(abs(c.x)*1.+(b-6.)*.62,3.)*step(6.3,b);
vec3 cc=(b>6.&&b<11.)?vec3(.03,.22,.09):vec3(.86,.82,.72);C=mix(C,cc,clamp(w,0.,1.));}`;
const hair=(f,col,a=.35,g=2.2)=>{const m=T(f,col,g,'diffuseColor.a*=tx.a;');m.alphaTest=a;m.roughness=.6;return m};
const brow=(col)=>{const m=T('eyebrow001.webp',col,1.6,'diffuseColor.a*=tx.a;');m.transparent=true;m.depthWrite=false;m.polygonOffset=true;m.polygonOffsetFactor=-4;return m};
const shoe=(col)=>std({map:tex('shoes01_diffuse.webp'),normalMap:tex('shoes01_normal.webp',0),color:col,roughness:.6});
export const CAST={
 heros:{yeux:'#6b4a2a',skin:{peau:'#e2ab8a',rouge:'#d9705c',levres:'#c46a5e',poil:'#4a3020',barbe:.22,joues:.55,crane:.9},mat:(n,t)=>({top:()=>T('shirt-knit.webp','#b3191e',2.1,NOEL),bottom:()=>T('Pants_wool.webp','#2c3c5c',3),shoes:()=>shoe('#ffffff'),hair:()=>hair('short02_diffuse.webp','#5a3720'),eyebrows:()=>brow('#3a2414')})[n]()},
 gerard:{yeux:'#4d6a80',skin:{peau:'#dda083',rouge:'#cf6152',levres:'#b8655a',poil:'#5c4a40',barbe:.5,joues:.8,age:.6},mat:(n,t)=>({top:()=>T('Polo_Base_Color.webp','#d8a52c',1.25),bottom:()=>T('Pants_wool.webp','#8a7253',3),shoes:()=>shoe('#d9cbb8'),eyebrows:()=>brow('#4a3a30'),facial_hair:()=>hair('MoustacheViking.webp','#6a5344'),glasses:()=>std({color:'#1c1512',roughness:.25})})[n]()},
 noel:{yeux:'#3f78a8',skin:{peau:'#e6ac92',rouge:'#dd5548',levres:'#c0605a',poil:'#e8e4de',barbe:0,joues:1,age:.9},mat:(n,t)=>({top:()=>T('shirt-knit.webp','#c0101a',2.1),bottom:()=>T('Pants_wool.webp','#b00f18',3),shoes:()=>std({map:tex('BootsAnkleM.webp'),normalMap:tex('BootsAnkle-norm.webp',0),color:'#888',roughness:.45}),eyebrows:()=>brow('#f3efe8'),facial_hair:()=>(m=>{m.emissive.set('#8d8a86');m.emissiveIntensity=.35;return m})(hair('BeardViking.webp','#fffaf2',.2,6)),hat:()=>std({map:tex('xmascap.webp')})})[n]()}};
