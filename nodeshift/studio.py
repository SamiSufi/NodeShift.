import json
from .engine import solve, matched_cases

def frames(base):
    rows=[]
    for i in range(121):
        a,b=matched_cases(base,i/200)
        pa,pb=solve(a),solve(b)
        rows.append([pa.rate,pa.pwf,pb.pwf,a.pi,b.resistance])
    return rows

def studio(base):
    return TEMPLATE.replace('ROWS_HERE',json.dumps(frames(base))).replace('PR_HERE',str(base.reservoir_bar)).replace('STATIC_HERE',str(base.wellhead_bar+base.head_bar))

TEMPLATE="""<!doctype html><meta charset="utf-8"><style>
*{box-sizing:border-box}body{margin:0;color:#152d47;background:#f5f7fb;font:14px system-ui;font-variant-numeric:tabular-nums}
main{border:1px solid #dbe3ee;border-radius:16px;background:linear-gradient(120deg,#ffffff,#ffffff 65%);padding:20px}
header,footer,.line{display:flex;align-items:center;justify-content:space-between;gap:12px}
h2{margin:0;font-size:21px;letter-spacing:-.6px}small,span{color:#53677c;font-size:12px}button{background:#f0f5fd;border:1px solid #d5dfeb;padding:10px 14px;border-radius:8px;color:#154479;cursor:pointer;font-weight:600}#play{background:#1557ce;color:#ffffff;border:0;min-width:95px}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);margin:20px 0 14px;border-block:1px solid #dbe3ee;padding:16px 0;gap:12px}
b{display:block;font-size:clamp(22px,2.9vw,30px);letter-spacing:-1px;margin:4px 0}i{font-style:normal;color:#52657b;font-size:12px}
.a{color:#145aca}.b{color:#c3540a}canvas{display:block;width:100%;height:300px}
footer{margin-top:12px}input{flex:1;min-width:50px;accent-color:#145aca}output{width:56px;text-align:right;font-weight:650}
@media(max-width:660px){main{padding:12px}.metrics{grid-template-columns:1fr 1fr;padding:8px 0;margin:8px 0}header small,.line span:last-child{display:none}h2{font-size:16px}canvas{height:245px}footer{gap:5px}button{padding:8px}.line{font-size:11px}}
section{display:grid;grid-template-columns:minmax(0,1fr) 23%;margin-top:10px}#well{background:#f3f7fb;border-radius:10px}canvas{min-width:0}footer{padding:10px;background:#f1f6fc;border-radius:10px}#play{min-width:130px}button:hover{filter:brightness(.94)}@media(max-width:600px){footer{flex-wrap:wrap}footer span{display:none}section{grid-template-columns:minmax(0,1fr) 70px}#play{min-width:90px}.metrics b{font-size:19px}}</style><main><header><div><h2>Matched production decline</h2><small>Two independent cases · steady-state sweep</small></div><button id="full">Full screen</button></header><footer><button id="play">▶ Play animation</button><button id="reset">Reset</button><span>Rate loss</span><input aria-label="Rate decline" type="range" min="0" max="120" value="50"><output></output></footer>
<div class="metrics"><div><span>Both cases · bbl/d</span><b id="q"></b><i id="loss"></i></div><div><span>A · Flowing BHP</span><b class="a" id="a"></b><i id="pi"></i></div><div><span>B · Flowing BHP</span><b class="b" id="b"></b><i id="k"></i></div><div><span>Pressure gap</span><b id="gap"></b><i>bar · B minus A</i></div></div>
<div class="line"><strong class="a">A &nbsp; Lower productivity</strong><strong class="b">B &nbsp; Higher resistance</strong><span>Dashed curves · baseline</span></div>
<section><canvas aria-label="Nodal pressure versus rate with shared rate marker"></canvas><canvas id="well" aria-label="Illustrative upward flow through well tubing"></canvas></section>
</main>
<script>
const rows=ROWS_HERE,pr=PR_HERE,head=STATIC_HERE,el=id=>document.getElementById(id),c=document.querySelector('canvas'),r=document.querySelector('input'),ctx=c.getContext('2d'),A='#145aca',B='#c3540a';
let running=false,start=0,from=0;
function draw(){
let n=+r.value,[q,a,b,j,k]=rows[n],base=rows[0],w=c.clientWidth,h=c.clientHeight,d=devicePixelRatio||1;
c.width=w*d;c.height=h*d;ctx.scale(d,d);
for(let [id,v] of Object.entries({q:Math.round(q).toLocaleString('en-US'),a:a.toFixed(1)+' bar',b:b.toFixed(1)+' bar',gap:(b-a).toFixed(1),pi:'PI '+j.toFixed(2)+' bbl/d/bar',k:'K '+k.toFixed(2)+' bar/(kbpd)²',loss:Math.round(base[0]-q).toLocaleString('en-US')+' bbl/d lost'}))el(id).textContent=v;
document.querySelector('output').textContent=(n/2).toFixed(1)+'%';
let max=base[0]*1.16,lo=head-(pr-head)*.12,hi=pr+(pr-head)*.04,X=v=>52+v/max*(w-72),Y=p=>32+(hi-p)/(hi-lo)*(h-75);
function line(x,y,u,v,col,size=1){ctx.strokeStyle=col;ctx.lineWidth=size;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke()}
function label(t,x,y,col='#485c74',align='left'){ctx.textAlign=align;ctx.font='12px system-ui';ctx.fillStyle=col;ctx.fillText(t,x,y)}
label('Flowing BHP · bar abs',5,19);label('Liquid rate · bbl/d',w/2,h-3,'#485c74','center');
for(let i=0;i<=4;i++){let p=head+(pr-head)*i/4,y=Y(p),v=max*i/4;line(52,y,w-20,y,'#e1e8f0');label(p.toFixed(1),46,y+4,undefined,'right');label(Math.round(v),X(v),h-24,undefined,'center')}
ctx.save();ctx.beginPath();ctx.rect(52,32,w-72,h-75);ctx.clip();
function curve(fn,col,base){ctx.setLineDash(base?[5,5]:[]);ctx.beginPath();for(let i=0;i<=240;i++){let v=i*max/240;ctx.lineTo(X(v),Y(fn(v)))}ctx.strokeStyle=col;ctx.lineWidth=base?1.7:2.8;ctx.stroke()}
curve(v=>pr-v/base[3],'#899bad',true);curve(v=>head+base[4]*(v/1000)**2,'#899bad',true);
curve(v=>pr-v/j,A,false);curve(v=>head+k*(v/1000)**2,B,false);
line(X(q),Y(a),X(q),Y(b),'#4e6680',2);ctx.setLineDash([3,4]);line(X(q),Y(a),X(q),h-43,'#70839c');ctx.restore();
for(let [p,col,t,dy] of [[a,A,'A',16],[b,B,'B',-10]]){ctx.fillStyle=col;ctx.beginPath();ctx.arc(X(q),Y(p),5,0,7);ctx.fill();label(t,X(q)+10,Y(p)+dy,col)}
}
let offset=0,last=0;
function well(t){
 const e=el('well'),g=e.getContext('2d'),w=e.clientWidth,h=e.clientHeight,x=w/2,d=devicePixelRatio||1;
 e.width=w*d;e.height=h*d;g.scale(d,d);
 const rate=rows[+r.value][0]/rows[0][0];
 if(running)offset+=Math.min(50,t-last)*.086*rate;
 last=t;
 function rect(x,y,w,h,color){g.fillStyle=color;g.fillRect(x,y,w,h)}
 for(let i=0;i<12;i++){rect(0,51+i*17,w,17,['#dce6ed','#d2dfe9','#e4ecf3','#cddde7'][i%4])}
 rect(0,h-69,w,69,'#ebd9b1');
 for(let i=0;i<80;i++)rect(i*29%w,h-67+(i*17%65),2,2,'#c2a16a');
 rect(x-16,43,32,h-59,'#697f91');rect(x-13,43,26,h-61,'#f6f9fb');rect(x-9,39,18,h-59,'#243f60');rect(x-7,39,14,h-61,'#a4dcf9');
 rect(x-22,43,44,5,'#24415f');rect(x-10,29,20,12,'#1859a7');rect(x,31,w/2,6,'#24415f');
 for(let i=0;i<4;i++)for(let side of [-1,1]){let y=h-29-i*10;rect(x+side*8,y,side*15,3,'#466583');rect(x+side*(9+(offset+i*7)%(x-10)),y,side*4,3,'#005ac5')}
 for(let i=0;i<12;i++){let y=h-24-(offset+i*(h-65)/12)%(h-65);g.beginPath();g.moveTo(x-4,y+4);g.lineTo(x,y-2);g.lineTo(x+4,y+4);g.lineWidth=2;g.strokeStyle=A;g.stroke()}
 g.textAlign='center';g.font='bold 11px system-ui';g.fillStyle='#274761';g.fillText('Flow ↑',x,18);
 if(running)requestAnimationFrame(well)
}
function stop(){running=false;el('play').textContent='▶ Play animation'}
function tick(t){if(!running)return;if(!start)start=t;r.value=Math.min(120,from+Math.floor((t-start)/110));draw();if(+r.value>=120)stop();else requestAnimationFrame(tick)}
el('play').onclick=()=>{if(running){stop();el('play').textContent='Resume';return}from=el('play').textContent==='Resume'?+r.value:0;running=true;requestAnimationFrame(well);start=0;el('play').textContent='Pause';requestAnimationFrame(tick)};
r.oninput=()=>{stop();draw()};el('reset').onclick=()=>{stop();r.value=0;draw()};
el('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{el('full').textContent='Use browser F11'}};
document.onfullscreenchange=()=>{el('full').textContent=document.fullscreenElement?'Exit full screen':'Full screen';el('well').style.height=c.style.height=document.fullscreenElement?'55vh':'';draw()};window.onresize=()=>{draw();if(!running)well(0)};draw();well(0)
</script>"""
