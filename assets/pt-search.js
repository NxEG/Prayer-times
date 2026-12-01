(function(){var f=document.getElementById('csearch');if(!f)return;var q=f.querySelector('input'),ul=f.querySelector('ul'),data=null,loading=0,act=-1,cur=[];
function nz(s){return String(s).toLowerCase().replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[أإآٱ]/g,'ا').replace(/ة/g,'ه').replace(/ى/g,'ي').replace(/ؤ/g,'و').replace(/ئ/g,'ي').replace(/[^a-z0-9\u0621-\u064A ]/g,' ').replace(/\s+/g,' ').trim()}
function load(cb){if(data)return cb();if(loading)return;loading=1;fetch('/assets/cities.json').then(function(r){return r.json()}).then(function(j){data=j.map(function(c){return{s:c[0],n:c[1],e:c[2],r:c[3],k:nz(c[1]),k2:nz(c[2]),kr:nz(c[3])}});cb()}).catch(function(){loading=0})}
function score(c,t){var a=[c.k,c.k2],i,w,best=0;for(i=0;i<2;i++){if(a[i]===t)return 100;if(a[i].indexOf(t)===0)best=Math.max(best,80);else if((' '+a[i]).indexOf(' '+t)>-1)best=Math.max(best,60);else if(a[i].indexOf(t)>-1)best=Math.max(best,40)}if(!best&&c.kr.indexOf(t)>-1)best=10;return best}
function render(){var t=nz(q.value),h='',i;act=-1;if(!t){ul.hidden=true;q.setAttribute('aria-expanded','false');return}
cur=data.map(function(c){return[score(c,t),c]}).filter(function(x){return x[0]>0}).sort(function(a,b){return b[0]-a[0]||a[1].n.localeCompare(b[1].n,'ar')}).slice(0,8).map(function(x){return x[1]});
if(!cur.length)h='<li class="none">لا توجد مدينة بهذا الاسم</li>';else for(i=0;i<cur.length;i++)h+='<li role="option" id="cs'+i+'"><a href="/prayer-times-'+cur[i].s+'.html"><b>'+cur[i].n+'</b><small>'+cur[i].r+'</small></a></li>';
ul.innerHTML=h;ul.hidden=false;q.setAttribute('aria-expanded','true')}
function mark(n){var l=ul.querySelectorAll('li[role=option]');if(!l.length)return;act=(n+l.length)%l.length;for(var i=0;i<l.length;i++)l[i].className=i==act?'on':'';q.setAttribute('aria-activedescendant',l[act].id)}
q.addEventListener('focus',function(){load(function(){if(q.value)render()})});
q.addEventListener('input',function(){load(render)});
q.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){e.preventDefault();mark(act+1)}else if(e.key==='ArrowUp'){e.preventDefault();mark(act-1)}else if(e.key==='Enter'){var a=ul.querySelector('li.on a')||ul.querySelector('li[role=option] a');if(a){e.preventDefault();location.href=a.href}}else if(e.key==='Escape'){q.value='';ul.hidden=true;q.blur()}});
document.addEventListener('click',function(e){if(!f.contains(e.target))ul.hidden=true});
document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement.tagName!=='INPUT'){e.preventDefault();q.focus()}})})();
;(function(){try{if(window.matchMedia&&matchMedia('(hover:none)').matches){document.querySelectorAll('input[placeholder]').forEach(function(i){i.placeholder=i.placeholder.replace(/\s*\(\s*\/\s*\)\s*/,'').trim()})}}catch(e){}})();
