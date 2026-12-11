(function(){
var d=document, root=d.documentElement; root.classList.add('js');
var reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
// scroll reveal
var els=[].slice.call(d.querySelectorAll('.reveal'));
if('IntersectionObserver' in window && !reduce){
  var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.12});
  els.forEach(function(e){io.observe(e)});
}else{els.forEach(function(e){e.classList.add('in')})}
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
