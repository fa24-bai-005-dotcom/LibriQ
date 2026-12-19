(function(){
var $=function(s,r){return (r||document).querySelector(s)},$$=function(s,r){return Array.prototype.slice.call((r||document).querySelectorAll(s))};
var fmt=function(n){return Math.round(n).toLocaleString('en-US')};
var esc=function(s){return String(s).replace(/[&<>"']/g,function(c){return({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]})};
var clamp=function(v,a,b){return Math.min(b,Math.max(a,v))};
function rngf(seed){return function(){seed|=0;seed=seed+0x6D2B79F5|0;var t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}

/* ---------- demo data ---------- */
var R=rngf(11),DAYS=60,today=new Date(),D=[];
for(var i=0;i<DAYS;i++){
  var dt=new Date(today);dt.setDate(today.getDate()-(DAYS-1-i));
  var wk=dt.getDay(),wd=(wk>0&&wk<6)?34:-28;
  var total=Math.round(150+i*1.5+wd+R()*34-10);
  var fr=.31+.05*Math.sin(i/5)+(R()-.5)*.05,fake=Math.round(total*fr),unc=Math.round(total*(.13+(R()-.5)*.03));
  D.push({d:dt,label:dt.toLocaleDateString('en-US',{month:'short',day:'numeric'}),dow:wk,total:total,fake:fake,unc:unc,real:total-fake-unc,risk:Math.round(41+8*Math.sin(i/7)+R()*5)});
}
function sum(a,k){return a.reduce(function(s,x){return s+x[k]},0)}
var TOP=[['Health',46],['Politics',39],['Finance',33],['Science',24],['Local news',19],['Entertainment',14]];
var TYPES=[['Text',46,'var(--c1)'],['Link',24,'var(--c3)'],['Image',15,'var(--c2)'],['Video',9,'var(--c5)'],['Voice',6,'var(--c4)']];
var LAT=[['Text',1.8],['Link',3.2],['Image',5.6],['Voice',8.4],['Video',14.9]];
var HEAD=[['Miracle cure doctors do not want you to know about','Text','fake',91,'dailyr3veal.example'],['City council approves $4.2M road repair budget','Link','real',12,'cityledger.example'],['Leaked audio shows minister admitting to fraud','Voice','fake',84,'viralclips.example'],['New study links coffee to longer life, researchers say','Text','unc',52,'healthbuzz.example'],['Photo shows flooded airport after storm','Image','unc',47,'newsflash.example'],['Central bank holds interest rates steady','Link','real',9,'financewire.example'],['Video: vaccine microchip proof finally revealed','Video','fake',96,'truth-hub.example'],['School board delays vote on new schedule','Text','real',15,'localherald.example'],['Celebrity quits show after secret scandal, insiders say','Text','fake',78,'gossipdaily.example'],['Scientists confirm new species found in deep sea','Link','real',11,'sciencepost.example'],['Doctored image shows protest crowd twice the size','Image','fake',88,'patriotwave.example'],['Energy prices to fall sharply next month, sources say','Text','unc',58,'marketscoop.example'],['University publishes annual research funding report','Link','real',7,'uni-news.example'],['Voice note claims water supply poisoned tonight','Voice','fake',93,'whisper-net.example'],['Mayor opens new library downtown on Friday','Text','real',6,'cityledger.example'],['Clip of speech edited to change meaning','Video','fake',81,'viralclips.example'],['Product recall announced by major retailer','Link','real',14,'tradepress.example'],['Unverified list of banned foods circulates online','Text','unc',44,'foodtruth.example'],['Local team wins final in overtime','Text','real',5,'sportsline.example'],['Fake screenshot of official notice goes viral','Image','fake',86,'noticehub.example']];
var INV=[]; /* Live cases are loaded from the backend by core-api.js. */
var VN={fake:'Likely fake',unc:'Uncertain',real:'Likely real'},VC={fake:'var(--bad)',unc:'var(--warn)',real:'var(--good)'};

/* ---------- tooltip ---------- */
var tip=$('#tip');
function showTip(html,x,y){tip.innerHTML=html;tip.style.opacity=1;var w=tip.offsetWidth,hh=tip.offsetHeight;var l=x+16;if(l+w>innerWidth-8)l=x-w-16;var t=clamp(y-hh-12,8,innerHeight-hh-8);tip.style.left=l+'px';tip.style.top=t+'px'}
function hideTip(){tip.style.opacity=0}
function nice(max){var p=Math.pow(10,Math.floor(Math.log10(max))),f=max/p;var n=f<=1?1:f<=2?2:f<=2.5?2.5:f<=5?5:10;return n*p}

/* ---------- charts ---------- */
var redraw=[];
function lineChart(host,c){
  var W=host.clientWidth||600,H=c.h||260,m={l:44,r:16,t:14,b:28},iw=W-m.l-m.r,ih=H-m.t-m.b,n=c.labels.length;
  var ymax=c.ymax||nice(Math.max.apply(null,[].concat.apply([],c.series.map(function(s){return s.values})))*1.05),ymin=c.ymin||0;
  var X=function(i){return m.l+(n===1?iw/2:i*iw/(n-1))},Y=function(v){return m.t+ih-(v-ymin)/(ymax-ymin)*ih};
  var s='<svg viewBox="0 0 '+W+' '+H+'" height="'+H+'" role="img" aria-label="'+esc(c.aria||'Line chart')+'">';
  s+='<defs>'+c.series.map(function(se,k){return '<linearGradient id="'+c.id+'g'+k+'" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="'+se.color+'" stop-opacity=".28"/><stop offset="1" stop-color="'+se.color+'" stop-opacity="0"/></linearGradient>'}).join('')+'</defs>';
  for(var t=0;t<=4;t++){var v=ymin+(ymax-ymin)*t/4,y=Y(v);s+='<line x1="'+m.l+'" x2="'+(W-m.r)+'" y1="'+y+'" y2="'+y+'" stroke="'+(t===0?'var(--axis)':'var(--grid)')+'"/><text class="ax" x="'+(m.l-8)+'" y="'+(y+4)+'" text-anchor="end">'+(c.yFmt?c.yFmt(v):fmt(v))+'</text>'}
  var step=Math.max(1,Math.ceil(n/Math.max(3,Math.floor(W/95))));for(var i=0;i<n;i+=step){s+='<text class="ax" x="'+X(i)+'" y="'+(H-8)+'" text-anchor="'+(i===0?'start':'middle')+'">'+c.labels[i]+'</text>'}
  if(c.ref)s+='<line x1="'+X(0)+'" y1="'+Y(0)+'" x2="'+X(n-1)+'" y2="'+Y(ymax)+'" stroke="var(--axis)" stroke-dasharray="5 5"/>';
  c.series.forEach(function(se,k){
    var d=se.values.map(function(v,i){return (i?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)}).join(' ');
    if(se.area)s+='<path d="'+d+' L'+X(n-1)+' '+Y(ymin)+' L'+X(0)+' '+Y(ymin)+'Z" fill="url(#'+c.id+'g'+k+')"/>';
    s+='<path d="'+d+'" fill="none" stroke="'+se.color+'" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>';
    var lx=X(n-1),ly=Y(se.values[n-1]);s+='<circle cx="'+lx+'" cy="'+ly+'" r="4.5" fill="'+se.color+'" stroke="#1e190f" stroke-width="2"/>';
  });
  s+='<line id="'+c.id+'x" y1="'+m.t+'" y2="'+(m.t+ih)+'" stroke="var(--muted)" stroke-opacity=".6" style="display:none"/>'+c.series.map(function(se,k){return '<circle id="'+c.id+'d'+k+'" r="5" fill="'+se.color+'" stroke="#1e190f" stroke-width="2" style="display:none"/>'}).join('');
  s+='<rect id="'+c.id+'r" x="'+m.l+'" y="'+m.t+'" width="'+iw+'" height="'+ih+'" fill="transparent"/></svg>';
  host.innerHTML=s;
  var r=$('#'+c.id+'r',host),xl=$('#'+c.id+'x',host);
  function move(e){var b=r.getBoundingClientRect(),px=clamp(e.clientX-b.left,0,iw),i=Math.round(px/iw*(n-1));
    xl.style.display='';xl.setAttribute('x1',X(i));xl.setAttribute('x2',X(i));
    c.series.forEach(function(se,k){var d=$('#'+c.id+'d'+k,host);d.style.display='';d.setAttribute('cx',X(i));d.setAttribute('cy',Y(se.values[i]))});
    showTip('<b>'+c.labels[i]+'</b>'+c.series.map(function(se){return '<div><span><i style="background:'+se.color+'"></i>'+se.name+'</span><span>'+(c.tFmt?c.tFmt(se.values[i]):fmt(se.values[i]))+'</span></div>'}).join(''),e.clientX,e.clientY)}
  r.addEventListener('pointermove',move);r.addEventListener('pointerleave',function(){hideTip();xl.style.display='none';c.series.forEach(function(se,k){$('#'+c.id+'d'+k,host).style.display='none'})});
}
function arc(cx,cy,r,a0,a1){var p=function(a){return [cx+r*Math.cos(a),cy+r*Math.sin(a)]},s=p(a0),e=p(a1),big=a1-a0>Math.PI?1:0;return 'M'+s[0].toFixed(2)+' '+s[1].toFixed(2)+'A'+r+' '+r+' 0 '+big+' 1 '+e[0].toFixed(2)+' '+e[1].toFixed(2)}
function donut(host,data,center){
  var tot=data.reduce(function(s,d){return s+d.value},0),a=-Math.PI/2,gap=.035,S=190,svg='<svg viewBox="0 0 '+S+' '+S+'" width="'+S+'" height="'+S+'" role="img" aria-label="'+esc(center.aria)+'" style="margin:0 auto">';
  data.forEach(function(d,i){var sw=d.value/tot*Math.PI*2,a0=a+gap/2,a1=a+sw-gap/2;svg+='<path data-i="'+i+'" d="'+arc(S/2,S/2,72,a0,a1)+'" fill="none" stroke="'+d.color+'" stroke-width="26" stroke-linecap="butt" style="transition:stroke-width .15s;cursor:pointer"/>';a+=sw});
  svg+='<text x="'+S/2+'" y="'+(S/2+4)+'" text-anchor="middle" style="font:800 28px Manrope,sans-serif;fill:var(--text)">'+center.big+'</text><text x="'+S/2+'" y="'+(S/2+24)+'" text-anchor="middle" class="ax">'+center.small+'</text></svg>';
  var leg='<div class="dl">'+data.map(function(d){return '<div><i style="background:'+d.color+'"></i><span>'+d.name+'</span><b>'+(d.value/tot*100).toFixed(1)+'%</b></div>'}).join('')+'</div>';
  host.innerHTML=svg+leg;
  $$('path',host).forEach(function(p){var d=data[+p.getAttribute('data-i')];
    p.addEventListener('pointermove',function(e){p.setAttribute('stroke-width',31);showTip('<b>'+d.name.toUpperCase()+'</b><div><span>'+fmt(d.value)+'</span><span>'+(d.value/tot*100).toFixed(1)+'%</span></div>',e.clientX,e.clientY)});
    p.addEventListener('pointerleave',function(){p.setAttribute('stroke-width',26);hideTip()})});
}
function stacked(host,rows,keys,colors,labels){
  var W=host.clientWidth||400,H=240,m={l:40,r:8,t:10,b:28},iw=W-m.l-m.r,ih=H-m.t-m.b,max=nice(Math.max.apply(null,rows.map(function(r){return keys.reduce(function(s,k){return s+r[k]},0)}))*1.03),bw=Math.min(34,iw/rows.length*.62);
  var s='<svg viewBox="0 0 '+W+' '+H+'" height="'+H+'" role="img" aria-label="Verdicts by weekday, stacked columns">';
  for(var t=0;t<=4;t++){var y=m.t+ih-ih*t/4;s+='<line x1="'+m.l+'" x2="'+(W-m.r)+'" y1="'+y+'" y2="'+y+'" stroke="'+(t?'var(--grid)':'var(--axis)')+'"/><text class="ax" x="'+(m.l-8)+'" y="'+(y+4)+'" text-anchor="end">'+fmt(max*t/4)+'</text>'}
  rows.forEach(function(r,i){var cx=m.l+iw*(i+.5)/rows.length,y0=m.t+ih,tot=keys.reduce(function(s,k){return s+r[k]},0);
    s+='<g data-i="'+i+'" style="cursor:pointer">';
    keys.forEach(function(k,j){var h=r[k]/max*ih;y0-=h;s+='<rect x="'+(cx-bw/2)+'" y="'+y0+'" width="'+bw+'" height="'+Math.max(0,h-2)+'" rx="3" fill="'+colors[j]+'"/>'});
    s+='<rect x="'+(cx-iw/rows.length/2)+'" y="'+m.t+'" width="'+iw/rows.length+'" height="'+ih+'" fill="transparent"/></g><text class="ax" x="'+cx+'" y="'+(H-8)+'" text-anchor="middle">'+r.name+'</text>'});
  host.innerHTML=s+'</svg>';
  $$('g[data-i]',host).forEach(function(g){var r=rows[+g.getAttribute('data-i')];g.addEventListener('pointermove',function(e){showTip('<b>'+r.name.toUpperCase()+'</b>'+keys.map(function(k,j){return '<div><span><i style="background:'+colors[j]+'"></i>'+labels[j]+'</span><span>'+fmt(r[k])+'</span></div>'}).join(''),e.clientX,e.clientY)});g.addEventListener('pointerleave',hideTip)});
}
function groupBars(host,names,sa,sb){
  var W=host.clientWidth||600,H=270,m={l:40,r:8,t:20,b:34},iw=W-m.l-m.r,ih=H-m.t-m.b,gw=iw/names.length,bw=Math.min(40,gw*.3);
  var s='<svg viewBox="0 0 '+W+' '+H+'" height="'+H+'" role="img" aria-label="F1 score by model, same dataset and unseen dataset">';
  for(var t=0;t<=4;t++){var v=t/4,y=m.t+ih-ih*v;s+='<line x1="'+m.l+'" x2="'+(W-m.r)+'" y1="'+y+'" y2="'+y+'" stroke="'+(t?'var(--grid)':'var(--axis)')+'"/><text class="ax" x="'+(m.l-8)+'" y="'+(y+4)+'" text-anchor="end">'+v.toFixed(2)+'</text>'}
  names.forEach(function(nm,i){var cx=m.l+gw*(i+.5);
    [[sa[i],'var(--c3)',-bw/2-1],[sb[i],'var(--c2)',bw/2+1]].forEach(function(b){var h=b[0]*ih,x=cx+b[2]-bw/2,y=m.t+ih-h;
      s+='<path d="M'+x+' '+(m.t+ih)+'V'+(y+5)+'Q'+x+' '+y+' '+(x+5)+' '+y+'H'+(x+bw-5)+'Q'+(x+bw)+' '+y+' '+(x+bw)+' '+(y+5)+'V'+(m.t+ih)+'Z" fill="'+b[1]+'"/><text class="ax" x="'+(x+bw/2)+'" y="'+(y-6)+'" text-anchor="middle" style="fill:var(--text)">'+b[0].toFixed(2)+'</text>'});
    s+='<text class="ax" x="'+cx+'" y="'+(H-10)+'" text-anchor="middle">'+nm+'</text>'});
  host.innerHTML=s+'</svg>';
}
function spark(vals,color){var w=110,h=36,mx=Math.max.apply(null,vals),mn=Math.min.apply(null,vals),X=function(i){return 3+i*(w-8)/(vals.length-1)},Y=function(v){return h-4-(v-mn)/((mx-mn)||1)*(h-10)};
  var d=vals.map(function(v,i){return (i?'L':'M')+X(i).toFixed(1)+' '+Y(v).toFixed(1)}).join(' ');
  return '<svg class="spark" viewBox="0 0 '+w+' '+h+'" aria-hidden="true"><path d="'+d+' L'+X(vals.length-1)+' '+h+' L'+X(0)+' '+h+'Z" fill="'+color+'" opacity=".14"/><path d="'+d+'" fill="none" stroke="'+color+'" stroke-width="2" stroke-linejoin="round"/><circle cx="'+X(vals.length-1)+'" cy="'+Y(vals[vals.length-1])+'" r="3.5" fill="'+color+'"/></svg>'}
function hbars(host,rows,max,color,suffix){host.innerHTML=rows.map(function(r){return '<div class="r"><span>'+r[0]+'</span><div class="t"><i style="width:'+(r[1]/max*100)+'%;background:'+color+'"></i></div><b>'+r[1]+suffix+'</b></div>'}).join('')}

/* ---------- overview ---------- */
var range=30;
function renderOverview(){
  var cur=D.slice(-range),prev=D.slice(-2*range,-range);
  var defs=[['Analyses',sum(cur,'total'),sum(prev,'total'),'total','var(--c1)',''],['Flagged as fake',sum(cur,'fake'),sum(prev,'fake'),'fake','var(--c2)',''],['Avg risk score',Math.round(cur.reduce(function(s,x){return s+x.risk},0)/cur.length),Math.round(prev.reduce(function(s,x){return s+x.risk},0)/prev.length),'risk','var(--c3)',''],['Uncertain cases',sum(cur,'unc'),sum(prev,'unc'),'unc','var(--c4)','']];
  $('#kpis').innerHTML=defs.map(function(k){var ch=(k[1]-k[2])/k[2]*100,cls=Math.abs(ch)<1?'flat':(k[0]==='Flagged as fake'||k[0]==='Avg risk score'||k[0]==='Uncertain cases')?(ch>0?'down':'up'):(ch>0?'up':'down'),arrow=ch>0?'▲':ch<0?'▼':'■';
    return '<div class="card kpi"><span class="l">'+k[0]+'</span><div class="row"><span class="v">'+fmt(k[1])+'</span>'+spark(cur.map(function(x){return x[k[3]]}),k[4])+'</div><span class="delta '+cls+'">'+arrow+' '+Math.abs(ch).toFixed(1)+'% vs previous '+range+' days</span></div>'}).join('');
  $('#trendSub').textContent='Daily volume, last '+range+' days';
  lineChart($('#trend'),{id:'tr',labels:cur.map(function(x){return x.label}),series:[{name:'Analyses',color:'#cbbe8a',values:cur.map(function(x){return x.total}),area:true},{name:'Flagged as likely fake',color:'#e76624',values:cur.map(function(x){return x.fake})}],aria:'Daily analyses and flagged articles'});
  var rows=cur.slice().reverse().map(function(x){return '<tr><td>'+x.label+'</td><td class="num">'+x.total+'</td><td class="num">'+x.fake+'</td></tr>'}).join('');
  $('#trendTbl').innerHTML='<table class="dt"><thead><tr><th>Date</th><th class="num">Analyses</th><th class="num">Flagged</th></tr></thead><tbody>'+rows+'</tbody></table>';
  var f=sum(cur,'fake'),u=sum(cur,'unc'),r=sum(cur,'real');
  donut($('#verdictDonut'),[{name:'Likely fake',value:f,color:'#dc3c3d'},{name:'Uncertain',value:u,color:'#fbb315'},{name:'Likely real',value:r,color:'#0aac23'}],{big:fmt(f+u+r),small:'ANALYSES',aria:'Verdict mix donut chart'});
  hbars($('#topics'),TOP,60,'#e76624','%');
  var wd=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],o=[1,2,3,4,5,6,0],rowsW=o.map(function(k,i){var xs=D.filter(function(x){return x.dow===k});return {name:wd[i],fake:sum(xs,'fake')/(xs.length||1)|0,unc:sum(xs,'unc')/(xs.length||1)|0,real:sum(xs,'real')/(xs.length||1)|0}});
  stacked($('#weekday'),rowsW,['fake','unc','real'],['#dc3c3d','#fbb315','#0aac23'],['Likely fake','Uncertain','Likely real']);
  $('#feed').innerHTML=INV.slice(0,5).map(function(x){return '<div><span><span class="t" style="display:block">'+esc(x.title)+'</span><small>'+x.id+' · '+x.type+' · '+x.date+'</small></span><span class="pill '+x.verdict+'">'+VN[x.verdict]+'</span></div>'}).join('');
}
$$('#range button').forEach(function(b){b.addEventListener('click',function(){range=+b.getAttribute('data-d');$$('#range button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});renderOverview()})});
$('#tblBtn').addEventListener('click',function(){var t=$('#trendTbl'),c=$('#trend'),show=t.hidden;t.hidden=!show;c.hidden=show;this.textContent=show?'View as chart':'View as table';if(!show)renderOverview()});

/* ---------- analytics / models ---------- */
function renderAnalytics(){
  lineChart($('#riskLine'),{id:'rk',labels:D.map(function(x){return x.label}),series:[{name:'Average risk score',color:'#cbbe8a',values:D.map(function(x){return x.risk}),area:true}],ymin:30,ymax:60,yFmt:function(v){return Math.round(v)},tFmt:function(v){return v+' / 100'},aria:'Average risk score over 60 days'});
  donut($('#typeDonut'),TYPES.map(function(t){return {name:t[0],value:t[1],color:{ 'var(--c1)':'#cbbe8a','var(--c3)':'#338ced','var(--c2)':'#e76624','var(--c5)':'#e24d8b','var(--c4)':'#d28e05'}[t[2]]}}),{big:'100%',small:'SUBMISSIONS',aria:'Content type donut chart'});
  var H=$('#heat'),days=['Mon','Tue','Wed','Thu','Fri','Sat','Sun'],bins=['0','2','4','6','8','10','12','14','16','18','20','22'],mx=0,vals=[];
  days.forEach(function(d,i){var row=[];bins.forEach(function(b,j){var v=Math.round(20+80*Math.exp(-Math.pow((j-8.5)/2.4,2))*(i<5?1:.7)+30*Math.exp(-Math.pow((j-4)/1.6,2))*(i<5?.6:.3)+((i*7+j*5)%13));row.push(v);mx=Math.max(mx,v)});vals.push(row)});
  var h='<div class="heat"><span></span>'+bins.map(function(b){return '<span style="text-align:center">'+b+'h</span>'}).join('')+vals.map(function(row,i){return '<span class="d">'+days[i]+'</span>'+row.map(function(v,j){return '<span class="c" data-t="'+days[i]+' '+bins[j]+':00 · '+v+' analyses" style="opacity:'+(.1+.9*v/mx).toFixed(2)+'"></span>'}).join('')}).join('')+'</div>';
  H.innerHTML=h;$$('.c',H).forEach(function(c){c.addEventListener('pointermove',function(e){showTip(c.getAttribute('data-t'),e.clientX,e.clientY)});c.addEventListener('pointerleave',hideTip)});
  hbars($('#latency'),LAT,16,'#338ced',' s');
}
function renderModels(){
  var status=$('#trainingStatus');
  if(status && !status.textContent.trim()) status.textContent='Connect to the local backend to inspect model status.';
}

/* ---------- investigations ---------- */
var sortK='ts',sortDir=-1,vf='all',shown=12,query='';
function renderInv(){
  var rows=INV.filter(function(x){return (vf==='all'||x.verdict===vf)&&(!query||(x.title+x.id+x.source+x.type).toLowerCase().indexOf(query)>-1)});
  rows.sort(function(a,b){var A=a[sortK],B=b[sortK];return (A>B?1:A<B?-1:0)*sortDir});
  $('#inv tbody').innerHTML=rows.slice(0,shown).map(function(x){var col=x.risk>=70?'var(--bad)':x.risk>=40?'var(--warn)':'var(--good)';return '<tr><td class="mono" style="font:500 12px var(--mono)">'+x.id+'</td><td><div class="title">'+esc(x.title)+'</div></td><td>'+x.type+'</td><td><span class="pill '+x.verdict+'">'+VN[x.verdict]+'</span></td><td class="num"><span class="rbar"><i style="width:'+x.risk+'%;background:'+col+'"></i></span>'+x.risk+'</td><td class="mini">'+x.source+'</td><td class="num">'+x.date+'</td></tr>'}).join('')||'<tr><td colspan="7" class="empty">No investigations match.</td></tr>';
  $('#invCount').textContent='Showing '+Math.min(shown,rows.length)+' of '+rows.length;$('#more').hidden=shown>=rows.length;
  $('#invSub').textContent='Reference layout only. Live investigation records are available from the API-backed analyzer.';
}
$$('#inv th button').forEach(function(b){b.addEventListener('click',function(){var k=b.getAttribute('data-k');if(sortK===k)sortDir*=-1;else{sortK=k;sortDir=(k==='risk'||k==='ts')?-1:1}renderInv()})});
$$('#vfilter button').forEach(function(b){b.addEventListener('click',function(){vf=b.getAttribute('data-f');shown=12;$$('#vfilter button').forEach(function(x){x.setAttribute('aria-pressed',String(x===b))});renderInv()})});
$('#more').addEventListener('click',function(){shown+=12;renderInv()});
$('#q').addEventListener('input',function(){query=this.value.trim().toLowerCase();shown=12;if(location.hash!=='#investigations')location.hash='investigations';else renderInv()});

/* ---------- live backend analyzer (no demo classifier) ---------- */
var txt=$('#txt'),dom=$('#dom'),dtm;
function renderAnalyzer(){
  $('#gauge').innerHTML='<div class="mini" style="padding:22px;text-align:center">No prediction yet</div>';
  $('#vpill').className='pill';$('#vpill').textContent='Awaiting analysis';
  $('#vtitle').textContent='No trained model activated';
  $('#vsub').textContent='Text will be saved to the local investigation database. A real prediction requires a trained model.';
  $('#votes').textContent='No model outputs available.';
  $('#hl').textContent=txt.value ? txt.value.slice(0,700) : 'Submit text to see the saved investigation content.';
  $('#flags').innerHTML='<li><i style="background:var(--warn)"></i><span>Classification is disabled until a trained model is installed.</span></li><li><i style="background:var(--warn)"></i><span>Independent evidence verification is not part of Milestone 1.</span></li>';
  fetch('http://127.0.0.1:8000/health').then(function(r){return r.json()}).then(function(h){
    if(h.text_model!=='available'||$('#vtitle').textContent!=='No trained model activated')return;
    $('#vtitle').textContent='Model ready';
    $('#vsub').textContent='Paste an English article and run the analysis. The result is a model classification, not fact verification.';
    $('#flags').innerHTML='<li><i style="background:var(--warn)"></i><span>Verify every claim against original sources.</span></li>';
  }).catch(function(){});
}
/* ---------- routing ---------- */
var VIEWS={overview:['Overview',renderOverview],analyzer:['Universal analyzer',renderAnalyzer],text:['Text intelligence',function(){}],image:['Image OCR & forensics',function(){}],audio:['Audio intelligence',function(){}],video:['Video forensics',function(){}],documents:['Document intelligence',function(){}],investigations:['Investigations',renderInv],analytics:['Analytics',renderAnalytics],models:['Model training laboratory',renderModels],verification:['Claim verification',function(){}],research:['Evidence research',function(){}],sources:['Source credibility',function(){}],explain:['Explainable AI',function(){}],'english-signals':['English text signals',function(){}],forensics:['Media authenticity lab',function(){}],agents:['Agent workflow',function(){}],auth:['Accounts & roles',function(){}],reports:['Reports center',function(){}],comparison:['Model comparison',function(){}]},cur='overview';
function route(){var v=location.hash.replace('#','');if(!VIEWS[v])v='overview';cur=v;
  $$('.view').forEach(function(e){e.hidden=e.id!=='v-'+v});$$('.nav').forEach(function(n){if(n.getAttribute('data-v')===v)n.setAttribute('aria-current','page');else n.removeAttribute('aria-current')});
  $('#crumb').textContent=VIEWS[v][0];VIEWS[v][1]();hideTip();scrollTo(0,0)}
addEventListener('hashchange',route);
var rt;addEventListener('resize',function(){clearTimeout(rt);rt=setTimeout(function(){if(cur==='overview'||cur==='analytics'||cur==='models')VIEWS[cur][1]()},150)});
route();
})();
