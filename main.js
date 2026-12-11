(function(){
var d=document, root=d.documentElement; root.classList.add('js');
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
// scroll reveal
var els=[].slice.call(d.querySelectorAll('.reveal'));
if('IntersectionObserver' in window && !reduce){
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.12});
  els.forEach(function(e){io.observe(e)});
}else{els.forEach(function(e){e.classList.add('in')})}
// 3D architecture diagrams
[].slice.call(d.querySelectorAll('[data-dg]')).forEach(function(dg){
  var view=dg.querySelector('.dg-view'), fit=dg.querySelector('.dg-fit'), world=dg.querySelector('.dg-world');
  var RX=56, RZ=28, rx=RX, rz=RZ, spin=false, raf=0, moved=false;
  var apply=function(){world.style.setProperty('--rx',rx+'deg');world.style.setProperty('--rz',rz+'deg')};
  var size=function(){var w=view.clientWidth, s=Math.min(1,w/1100); fit.style.setProperty('--s',s); fit.style.transform='scale('+s+')';
    dg.style.setProperty('--inv',(0.85/s).toFixed(2)); world.style.setProperty('--inv',(0.85/s).toFixed(2)); view.style.height=Math.round(640*s)+'px'; dg.classList.toggle('compact',s<0.62)};
  size(); addEventListener('resize',size); if('ResizeObserver' in window) new ResizeObserver(size).observe(view);
  apply();
  // drag to rotate
  var sx=0, sy=0, drag=false;
  view.addEventListener('pointerdown',function(e){drag=true;moved=false;sx=e.clientX;sy=e.clientY;view.classList.add('drag')});
  addEventListener('pointermove',function(e){if(!drag)return; var dx=e.clientX-sx, dy=e.clientY-sy; if(Math.abs(dx)+Math.abs(dy)>4)moved=true; if(!moved)return;
    rz+=dx*0.45; rx=Math.max(30,Math.min(80,rx-dy*0.3)); sx=e.clientX; sy=e.clientY; apply()});
  addEventListener('pointerup',function(){drag=false;view.classList.remove('drag')});
  addEventListener('pointercancel',function(){drag=false;view.classList.remove('drag')});
  // auto-rotate and reset
  var tick=function(){if(!spin)return; rz+=0.25; apply(); raf=requestAnimationFrame(tick)};
  var sb=dg.querySelector('[data-act=spin]');
  sb.addEventListener('click',function(){spin=!spin; sb.setAttribute('aria-pressed',spin); if(spin){raf=requestAnimationFrame(tick)}});
  dg.querySelector('[data-act=reset]').addEventListener('click',function(){
    spin=false; sb.setAttribute('aria-pressed',false); cancelAnimationFrame(raf);
    var r0=rx, z0=((rz-RZ)%360+540)%360-180+RZ, t0=performance.now();   // shortest way round
    var step=function(t){var k=Math.min(1,(t-t0)/450), e=1-Math.pow(1-k,3); rx=r0+(RX-r0)*e; rz=z0+(RZ-z0)*e; apply(); if(k<1)requestAnimationFrame(step)};
    requestAnimationFrame(step)});
  // select a block or a step
  var boxes=[].slice.call(dg.querySelectorAll('.bx')), items=[].slice.call(d.querySelectorAll('.tsteps li'));
  var pick=function(n){boxes.forEach(function(b){b.classList.toggle('on',b.getAttribute('data-s')===String(n))});
    items.forEach(function(li){li.classList.toggle('on',li.getAttribute('data-s')===String(n))});};
  boxes.forEach(function(b){b.addEventListener('click',function(){if(moved)return; var n=b.getAttribute('data-s'); pick(n);
    var li=d.querySelector('.tsteps li[data-s="'+n+'"]'); if(li&&innerWidth<1000)li.scrollIntoView({behavior:'smooth',block:'center'})})});
  items.forEach(function(li){li.addEventListener('mouseenter',function(){pick(li.getAttribute('data-s'))});li.addEventListener('click',function(){pick(li.getAttribute('data-s'))});
    li.addEventListener('mouseleave',function(){pick(0)})});
});
if(reduce) return;
// hero 3D parallax
var hero=d.querySelector('.hero3d'), lap=d.querySelector('.laptop');
if(hero&&lap&&matchMedia('(hover: hover)').matches){
  hero.addEventListener('pointermove',function(e){var r=hero.getBoundingClientRect();
    var x=(e.clientX-r.left)/r.width-.5, y=(e.clientY-r.top)/r.height-.5;
    lap.style.setProperty('--ry',(-16+x*14)+'deg'); lap.style.setProperty('--rx',(7-y*10)+'deg');});
  hero.addEventListener('pointerleave',function(){lap.style.removeProperty('--ry');lap.style.removeProperty('--rx')});
}
// card tilt
[].slice.call(d.querySelectorAll('.tilt')).forEach(function(c){
  if(!matchMedia('(hover: hover)').matches) return;
  c.addEventListener('pointermove',function(e){var r=c.getBoundingClientRect();
    var x=(e.clientX-r.left)/r.width, y=(e.clientY-r.top)/r.height;
    c.style.transform='perspective(900px) rotateX('+((.5-y)*9)+'deg) rotateY('+((x-.5)*11)+'deg) translateZ(8px)';
    c.style.setProperty('--mx',(x*100)+'%'); c.style.setProperty('--my',(y*100)+'%');});
  c.addEventListener('pointerleave',function(){c.style.transform=''});
});
// reading progress
var bar=d.querySelector('.progress');
if(bar){var f=function(){var h=d.documentElement; var p=h.scrollTop/(h.scrollHeight-h.clientHeight||1); bar.style.transform='scaleX('+Math.min(1,Math.max(0,p))+')'};
  addEventListener('scroll',f,{passive:true});f();}
})();
