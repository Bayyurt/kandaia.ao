/*! edition-shell.js — Kanda IA shared runtime for newsletter editions.
 * Syncs --riso-top below header.top.kanda-site-top, ensures .riso-ambient exists,
 * keeps sticky .chips.stuck accurate, lights header nav stickers, guards #logo position,
 * and silently fetches Luanda weather if the edition header has no .wx-strip.
 */
(function(){
'use strict';
const R=document.documentElement;
const rm=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches;
const hdr=document.querySelector('header.top.kanda-site-top')||document.querySelector('header.top');

// Fallback .riso-ambient if missing
if(!document.querySelector('.riso-ambient')){
  const ra=document.createElement('div');
  ra.className='riso-ambient';
  ra.setAttribute('aria-hidden','true');
  ra.innerHTML='<span class="riso-blob riso-blob-l"></span><span class="riso-blob riso-blob-r"></span><span class="riso-ring"></span><span class="riso-ghost">IA</span><span class="riso-crop rc-tl"></span><span class="riso-crop rc-tr"></span><span class="riso-crop rc-bl"></span><span class="riso-crop rc-br"></span><div class="riso-rail riso-rail-l"><div class="riso-swatches"><i></i><i></i><i></i><i></i></div><span class="riso-vtext">LUANDA · #KANDAIA</span></div><div class="riso-rail riso-rail-r"><span class="riso-vtext">KANDA IA · RISO PRINT</span><div class="riso-ticks"></div></div>';
  document.body.insertBefore(ra,hdr||document.body.firstChild);
}

// Keep --riso-top synced with sticky site header height
function getHdrH(){return hdr?Math.round(hdr.getBoundingClientRect().height):0;}
function syncRisoTop(){
  const h=getHdrH();
  R.style.setProperty('--riso-top',h+'px');
  return h;
}
syncRisoTop();
addEventListener('resize',syncRisoTop,{passive:true});
addEventListener('load',syncRisoTop,{passive:true});
if(hdr&&window.ResizeObserver){new ResizeObserver(syncRisoTop).observe(hdr);}

// Keep sticky .chips.stuck accurate below the sticky header
const chips=document.getElementById('navChips')||document.querySelector('.chips');
if(chips){
  const chk=()=>{
    const h=getHdrH();
    const s=chips.getBoundingClientRect().top<=h+2&&window.scrollY>8;
    chips.classList.toggle('stuck',s);
  };
  addEventListener('scroll',chk,{passive:true});
  addEventListener('resize',chk,{passive:true});
  addEventListener('load',chk,{passive:true});
  chk();
}

// Sync <html lang> when bilingual buttons are clicked (older editions only set data-lang)
if(hdr){
  hdr.querySelectorAll('.lang button[data-l]').forEach(btn=>{
    btn.addEventListener('click',()=>{
      const l=btn.dataset.l==='en'?'en':'pt';
      R.setAttribute('lang',l);
      const nav=hdr.querySelector('.nav');
      if(nav)nav.setAttribute('aria-label',l==='en'?'Main navigation':'Navegação principal');
    });
  });
}

// Nav sticker echo + avatar proximity lighting (matches assets/kanda-avatar.js)
const navEl=hdr?hdr.querySelector('.nav'):null;
const navLinks=navEl?[...navEl.querySelectorAll('a')]:[];
const ECOLORS=['#ff48b0','#ffe800','#0078bf'];
const litTimers=new Map();

function navEcho(a,i){
  if(rm||!navEl)return;
  const nr=navEl.getBoundingClientRect(),ar=a.getBoundingClientRect();
  const e=document.createElement('span');
  e.className='nav-echo';
  e.style.left=((ar.left-nr.left)+ar.width/2)+'px';
  e.style.top=((ar.top-nr.top)+ar.height/2)+'px';
  e.style.background=ECOLORS[i%3];
  navEl.appendChild(e);
  setTimeout(()=>e.remove(),620);
}
function lightNav(a,i,ms){
  const was=a.classList.contains('is-lit');
  a.classList.add('is-lit');
  if(!was)navEcho(a,i);
  clearTimeout(litTimers.get(a));
  if(ms)litTimers.set(a,setTimeout(()=>a.classList.remove('is-lit'),ms));
}
if(navLinks.length){
  window.KandaNavTarget={pick(){
    const a=navLinks[(Math.random()*navLinks.length)|0];
    const r=a.getBoundingClientRect();
    if(!r.width||r.bottom<0||r.top>innerHeight)return null;
    return{el:a,cx:r.left+r.width/2,cy:r.top+r.height/2};
  }};
  navLinks.forEach(a=>{
    a.addEventListener('pointerenter',()=>{clearTimeout(litTimers.get(a));a.classList.add('is-lit');});
    a.addEventListener('focus',()=>{clearTimeout(litTimers.get(a));a.classList.add('is-lit');});
    a.addEventListener('pointerleave',()=>a.classList.remove('is-lit'));
    a.addEventListener('blur',()=>a.classList.remove('is-lit'));
  });
}

// Guard floating #logo so it never parks over header.top.kanda-site-top or PT|EN
const logo=document.getElementById('logo');
function guardLogo(){
  if(!logo||logo.style.position!=='fixed')return;
  const h=getHdrH();
  const top=parseFloat(logo.style.top);
  const left=parseFloat(logo.style.left);
  if(!Number.isNaN(top)&&!Number.isNaN(left)&&left>innerWidth-120&&top<h+6){
    logo.style.top=(h+10)+'px';
  }
}
if(logo){
  addEventListener('load',()=>{setTimeout(guardLogo,60);},{passive:true});
  addEventListener('resize',guardLogo,{passive:true});
  addEventListener('scroll',guardLogo,{passive:true});
  if(!rm&&navLinks.length){
    const watch=()=>{
      if(logo.style.position==='fixed'){
        const br=logo.getBoundingClientRect(),cx=br.left+br.width/2,cy=br.top+br.height/2;
        for(let i=0;i<navLinks.length;i++){
          const ar=navLinks[i].getBoundingClientRect();
          if(cx>ar.left-20&&cx<ar.right+20&&cy>ar.top-28&&cy<ar.bottom+28){
            lightNav(navLinks[i],i,950);
            break;
          }
        }
      }
      requestAnimationFrame(watch);
    };
    requestAnimationFrame(watch);
  }
}

// Silent Luanda weather strip fallback when header has no baked .wx-strip
if(hdr&&!hdr.querySelector('.wx-strip')){
  const el=document.createElement('p');
  el.className='wx-strip';
  el.setAttribute('role','status');
  el.setAttribute('title','Open-Meteo');
  el.hidden=true;
  hdr.insertBefore(el,hdr.firstChild);
  const WMO={0:['céu limpo','clear sky'],1:['principalmente limpo','mainly clear'],2:['parcialmente nublado','partly cloudy'],3:['nublado','overcast'],45:['nevoeiro','fog'],48:['nevoeiro com geada','depositing rime fog'],51:['garoa fraca','light drizzle'],61:['chuva fraca','slight rain'],63:['chuva moderada','moderate rain'],65:['chuva forte','heavy rain'],80:['aguaceiros fracos','slight rain showers'],95:['trovoada','thunderstorm']};
  const isBi=document.body&&!document.body.classList.contains('kanda-legacy-dark')&&!document.body.classList.contains('kanda-legacy-ed1');
  fetch('https://api.open-meteo.com/v1/forecast?latitude=-8.84&longitude=13.23&current=temperature_2m,weather_code&timezone=Africa%2FLuanda')
    .then(r=>{if(!r.ok)throw new Error('wx');return r.json();})
    .then(d=>{
      const cur=(d&&d.current)||{};
      if(cur.temperature_2m==null)return;
      const code=Number(cur.weather_code||0);
      const pair=WMO[code]||['código '+code,'code '+code];
      const ptT=String(cur.temperature_2m).replace('.',',');
      const enT=String(cur.temperature_2m);
      if(isBi){
        el.innerHTML='<span lang="pt">Luanda · '+ptT+'°C · '+pair[0]+'</span><span lang="en">Luanda · '+enT+'°C · '+pair[1]+'</span><span class="wx-src" aria-hidden="true"> · Open-Meteo</span>';
      }else{
        el.innerHTML='Luanda · '+enT+'°C · '+pair[1]+'<span class="wx-src" aria-hidden="true"> · Open-Meteo</span>';
      }
      el.hidden=false;
      el.classList.add('is-on');
      syncRisoTop();
    }).catch(function(){/* fail silent */});
}
})();
