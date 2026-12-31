// node render.js [images séparées par des virgules]
// node render.js ep1 [images]
const EP=process.argv[2]||'ep1';process.argv.splice(2,1);
const {chromium}=require('playwright'),fs=require('fs'),http=require('http'),path=require('path');
const root=path.resolve(__dirname,'..'),only=process.argv[2]?process.argv[2].split(',').map(Number):null,N=Math.round(require('./'+EP+'/story.json').duree*30),K=+process.env.K||4;
const DOS=__dirname+'/'+EP+'/f';const mime={'.js':'text/javascript','.html':'text/html','.json':'application/json','.woff2':'font/woff2','.webp':'image/webp'};
const s=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e||!f.startsWith(root)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':mime[path.extname(f)]||'text/plain'});r.end(d)})}).listen(0,'127.0.0.1',async()=>{
 fs.mkdirSync(DOS,{recursive:true});
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
 await Promise.all([...Array(K).keys()].map(async w=>{const p=await b.newPage();p.on('pageerror',e=>{console.log('ERREUR',e.message);process.exit(1)});
  await p.goto('http://127.0.0.1:'+s.address().port+'/serie/'+(process.env.PAGE||'index')+'.html?ep='+EP);await p.waitForFunction('window.ready');
  for(const f of (only||[...Array(N).keys()]).filter((v,i)=>i%K==w)){const d=await p.evaluate(f=>draw(f),f);fs.writeFileSync(`${DOS}/${String(f).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'))}}));
 await b.close();s.close()});
