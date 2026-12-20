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
*{box-sizing:border-box}body{margin:0;color:#edf4fa;background:#09121e;font:14px system-ui;font-variant-numeric:tabular-nums}
main{border:1px solid #2b4154;border-radius:16px;background:linear-gradient(120deg,#142738,#0e1b2a 65%);padding:20px}
header,footer,.line{display:flex;align-items:center;justify-content:space-between;gap:12px}
h2{margin:0;font-size:21px;letter-spacing:-.6px}small,span{color:#a6bbca;font-size:12px}button{background:#20384c;border:1px solid #385267;padding:10px 14px;border-radius:8px;color:white;cursor:pointer;font-weight:600}#play{background:#50e2d1;color:#082127;border:0;min-width:95px}
.metrics{display:grid;grid-template-columns:repeat(4,1fr);margin:20px 0 14px;border-block:1px solid #2b4154;padding:16px 0;gap:12px}
b{display:block;font-size:clamp(22px,3vw,36px);letter-spacing:-1px;margin:4px 0}i{font-style:normal;color:#91aabe;font-size:12px}
.a{color:#54e3cf}.b{color:#ffb674}canvas{display:block;width:100%;height:300px}
footer{margin-top:12px}input{flex:1;min-width:50px;accent-color:#54e3cf}output{width:56px;text-align:right;font-weight:650}
@media(max-width:660px){main{padding:12px}.metrics{grid-template-columns:1fr 1fr;padding:8px 0;margin:8px 0}header small,.line span:last-child{display:none}h2{font-size:16px}canvas{height:245px}footer{gap:5px}button{padding:8px}.line{font-size:11px}}
</style><main><header><div><h2>Matched production decline</h2><small>Two independent cases · steady-state sweep</small></div><button id="full">Full screen</button></header>
<div class="metrics"><div><span>Both cases · bbl/d</span><b id="q"></b><i id="loss"></i></div><div><span>A · Flowing BHP</span><b class="a" id="a"></b><i id="pi"></i></div><div><span>B · Flowing BHP</span><b class="b" id="b"></b><i id="k"></i></div><div><span>Pressure gap</span><b id="gap"></b><i>bar · B minus A</i></div></div>
<div class="line"><strong class="a">A &nbsp; Lower productivity</strong><strong class="b">B &nbsp; Higher resistance</strong><span>Dashed curves · baseline</span></div>
<canvas aria-label="Nodal pressure versus rate with shared rate marker"></canvas>
<footer><button id="play">▶ Replay</button><button id="reset">Reset</button><input aria-label="Rate decline" type="range" min="0" max="120" value="50"><output></output></footer></main>
<script>
const rows=ROWS_HERE,pr=PR_HERE,head=STATIC_HERE,el=id=>document.getElementById(id),c=document.querySelector('canvas'),r=document.querySelector('input'),ctx=c.getContext('2d'),A='#54e3cf',B='#ffb674';
let running=false,start=0,from=0;
function draw(){
let n=+r.value,[q,a,b,j,k]=rows[n],base=rows[0],w=c.clientWidth,h=c.clientHeight,d=devicePixelRatio||1;
c.width=w*d;c.height=h*d;ctx.scale(d,d);
for(let [id,v] of Object.entries({q:Math.round(q).toLocaleString('en-US'),a:a.toFixed(1)+' bar',b:b.toFixed(1)+' bar',gap:(b-a).toFixed(1),pi:'PI '+j.toFixed(2)+' bbl/d/bar',k:'K '+k.toFixed(2)+' bar/(kbpd)²',loss:Math.round(base[0]-q).toLocaleString('en-US')+' bbl/d lost'}))el(id).textContent=v;
document.querySelector('output').textContent=(n/2).toFixed(1)+'%';
let max=base[0]*1.16,lo=head-(pr-head)*.12,hi=pr+(pr-head)*.04,X=v=>52+v/max*(w-72),Y=p=>32+(hi-p)/(hi-lo)*(h-75);
function line(x,y,u,v,col,size=1){ctx.strokeStyle=col;ctx.lineWidth=size;ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(u,v);ctx.stroke()}
function label(t,x,y,col='#aac0d1',align='left'){ctx.textAlign=align;ctx.font='12px system-ui';ctx.fillStyle=col;ctx.fillText(t,x,y)}
label('Flowing BHP · bar abs',5,19);label('Liquid rate · bbl/d',w/2,h-3,'#aac0d1','center');
for(let i=0;i<=4;i++){let p=head+(pr-head)*i/4,y=Y(p),v=max*i/4;line(52,y,w-20,y,'#294155');label(p.toFixed(1),46,y+4,undefined,'right');label(Math.round(v),X(v),h-24,undefined,'center')}
ctx.save();ctx.beginPath();ctx.rect(52,32,w-72,h-75);ctx.clip();
function curve(fn,col,base){ctx.setLineDash(base?[5,5]:[]);ctx.beginPath();for(let i=0;i<=240;i++){let v=i*max/240;ctx.lineTo(X(v),Y(fn(v)))}ctx.strokeStyle=col;ctx.lineWidth=base?1.7:2.8;ctx.stroke()}
curve(v=>pr-v/base[3],'#93aabc',true);curve(v=>head+base[4]*(v/1000)**2,'#93aabc',true);
curve(v=>pr-v/j,A,false);curve(v=>head+k*(v/1000)**2,B,false);
line(X(q),Y(a),X(q),Y(b),'#edf5ff',2);ctx.setLineDash([3,4]);line(X(q),Y(a),X(q),h-43,'#ceddea');ctx.restore();
for(let [p,col,t,dy] of [[a,A,'A',16],[b,B,'B',-10]]){ctx.fillStyle=col;ctx.beginPath();ctx.arc(X(q),Y(p),5,0,7);ctx.fill();label(t,X(q)+10,Y(p)+dy,col)}
}
function stop(){running=false;el('play').textContent='▶ Replay'}
function tick(t){if(!running)return;if(!start)start=t;r.value=Math.min(120,from+Math.floor((t-start)/110));draw();if(+r.value>=120)stop();else requestAnimationFrame(tick)}
el('play').onclick=()=>{if(running){stop();el('play').textContent='Resume';return}from=el('play').textContent==='Resume'?+r.value:0;running=true;start=0;el('play').textContent='Pause';requestAnimationFrame(tick)};
r.oninput=()=>{stop();draw()};el('reset').onclick=()=>{stop();r.value=0;draw()};
el('full').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{el('full').textContent='Use browser F11'}};
document.onfullscreenchange=()=>{el('full').textContent=document.fullscreenElement?'Exit full screen':'Full screen';c.style.height=document.fullscreenElement?'55vh':'';draw()};window.onresize=draw;draw()
</script>"""
