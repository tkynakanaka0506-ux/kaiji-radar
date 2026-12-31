// 共有用の画像 radar/ogp.jpg(1200×630)を、本物の画面の題名と計器から作る。
//   node design/radar_ogp.cjs radar radar/ogp.jpg   (Playwrightが要る。公開先では使わない)
const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const [root,out]=process.argv.slice(2),TYPE={'.html':'text/html','.json':'application/json','.webp':'image/webp','.css':'text/css'};
const LAYOUT=`body{height:630px;overflow:hidden}header .tools,header .lead,main,footer,nav,#tabs,.gauge,.lines,.cbot,.hub,.notice{display:none!important}
header{position:absolute;z-index:2;left:64px;top:150px;padding:0;display:block;max-width:none}.title{--w:470px;--h:62px;--s:77px;width:auto}
.cockpit{position:absolute;inset:0;max-width:none;padding:0;display:block}.core{position:absolute;left:742px;top:105px;width:420px;height:420px;display:block}.dial{width:420px;margin:0}
.copy{position:absolute;z-index:2;left:64px;top:352px;font:700 33px/1.6 var(--sans);letter-spacing:.04em;white-space:nowrap}`;
(async()=>{const s=http.createServer((q,r)=>{const f=path.join(root,q.url.split('?')[0].replace(/\/$/,'/index.html'));if(!fs.existsSync(f)){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':TYPE[path.extname(f)]||'text/plain'});r.end(fs.readFileSync(f))}).listen(0);
const b=await chromium.launch(),p=await b.newPage({viewport:{width:1200,height:630},reducedMotion:'reduce'});
await p.goto(`http://127.0.0.1:${s.address().port}/`,{waitUntil:'networkidle'});await p.addStyleTag({content:LAYOUT});
await p.evaluate(()=>{const c=document.createElement('p');c.className='copy';c.innerHTML='大株主・自社株買い・決算を、<br>ひとつの画面で。';document.body.append(c);scrollTo(0,0)});
await p.waitForTimeout(2500);await p.screenshot({path:out,type:'jpeg',quality:88});await b.close();s.close()})()
