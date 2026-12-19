(function(){
var $=function(s){return document.querySelector(s)},REDUCED=matchMedia('(prefers-reduced-motion: reduce)').matches;
var svg=$('#bot'),head=$('#head'),face=$('#face'),body=$('#body'),pups=[].slice.call(document.querySelectorAll('.pup')),armR=$('#armR');
var clamp=function(v,a,b){return Math.min(b,Math.max(a,v))};
var tx=0,ty=0,cx=0,cy=0,last=performance.now(),idle=true;

function aim(x,y){
  var r=head.getBoundingClientRect(),hx=r.left+r.width/2,hy=r.top+r.height/2;
  tx=clamp((x-hx)/(innerWidth*.45),-1,1);ty=clamp((y-hy)/(innerHeight*.45),-1,1);
  last=performance.now();idle=false;
}
addEventListener('pointermove',function(e){aim(e.clientX,e.clientY)},{passive:true});
addEventListener('pointerdown',function(e){aim(e.clientX,e.clientY)},{passive:true});

function frame(t){
  if(!REDUCED&&t-last>4500){idle=true;tx=Math.sin(t/1700)*.55;ty=Math.sin(t/2300)*.25}
  cx+=(tx-cx)*.11;cy+=(ty-cy)*.11;
  head.style.transform='translate('+(cx*8).toFixed(2)+'px,'+(cy*3).toFixed(2)+'px) rotate('+(cx*10+(REDUCED?0:Math.sin(t/1400)*4)).toFixed(2)+'deg)';
  face.style.transform='translate('+(cx*7).toFixed(2)+'px,'+(cy*8).toFixed(2)+'px)';
  body.style.transform='translate('+(cx*2.5).toFixed(2)+'px,0)';
  var px=(cx*6).toFixed(2),py=(cy*5).toFixed(2);
  pups.forEach(function(p){p.style.transform='translate('+px+'px,'+py+'px)'});
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

/* blink */
function blink(){svg.classList.add('blink');setTimeout(function(){svg.classList.remove('blink')},140);setTimeout(blink,2600+Math.random()*3400)}
setTimeout(blink,2000);

/* wave */
var waving=false,bubble=$('#bubble');
$('#hi').addEventListener('click',function(){
  if(waving)return;waving=true;
  svg.classList.add('happy');bubble.classList.add('show');
  var up='rotate(-158deg)',a='rotate(-138deg)',b='rotate(-182deg)';
  var anim=armR.animate([
    {transform:'rotate(0deg)'},{transform:up,offset:.18},
    {transform:a,offset:.3},{transform:b,offset:.42},{transform:a,offset:.54},{transform:b,offset:.66},{transform:a,offset:.78},{transform:up,offset:.86},
    {transform:'rotate(0deg)'}
  ],{duration:2600,easing:'ease-in-out'});
  anim.onfinish=function(){svg.classList.remove('happy');waving=false};
  setTimeout(function(){bubble.classList.remove('show')},3400);
});
})();
