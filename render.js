const {chromium}=require('playwright'),fs=require('fs');const only=process.argv[2]?process.argv[2].split(',').map(Number):null;
fs.mkdirSync('f',{recursive:true});
(async()=>{const b=await chromium.launch(),K=only?1:4;await Promise.all([...Array(K).keys()].map(async w=>{const p=await b.newPage();p.on('pageerror',e=>console.log('ERR',e.message));
const font=fs.readFileSync('node_modules/@fontsource/anton/files/anton-latin-400-normal.woff2').toString('base64');
await p.setContent('<canvas id=c width=1080 height=1920></canvas>');await p.addScriptTag({content:fs.readFileSync('scene.js','utf8')});
await p.evaluate(async s=>{const f=new FontFace('Anton',`url(data:font/woff2;base64,${s})`);await f.load();document.fonts.add(f);c=document.getElementById('c').getContext('2d',{willReadFrequently:true})},font);
const L=only||[...Array(540).keys()].filter(i=>i%K==w);for(const f of L){const d=await p.evaluate(f=>{draw(f);return document.getElementById('c').toDataURL('image/jpeg',.95)},f);fs.writeFileSync(`f/${String(f).padStart(4,'0')}.jpg`,Buffer.from(d.split(',')[1],'base64'))}}));await b.close()})()
