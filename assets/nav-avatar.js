(function(){
 'use strict';
 const nav = document.querySelector('header.top .nav');
 if (!nav) return;
 const links = Array.from(nav.querySelectorAll('a'));
 if (!links.length) return;
 links.forEach((a, i) => a.dataset.i = String(i));
 const rm = matchMedia('(prefers-reduced-motion: reduce)').matches;
 const COLORS = ['#ff48b0', '#ffe800', '#0078bf'];
 const litTimers = new Map();

 function spawnEcho(x, y, color) {
  if (rm) return;
  const e = document.createElement('span');
  e.className = 'nav-echo';
  e.style.left = x + 'px';
  e.style.top = y + 'px';
  e.style.background = color;
  nav.appendChild(e);
  setTimeout(() => e.remove(), 620);
 }

 function lightLink(a, duration) {
  const wasLit = a.classList.contains('is-lit');
  a.classList.add('is-lit');
  if (!wasLit) {
   const nr = nav.getBoundingClientRect();
   const ar = a.getBoundingClientRect();
   const cx = (ar.left - nr.left) + ar.width / 2;
   const cy = (ar.top - nr.top) + ar.height / 2;
   spawnEcho(cx, cy, COLORS[Number(a.dataset.i || 0) % COLORS.length]);
  }
  clearTimeout(litTimers.get(a));
  if (duration) {
   litTimers.set(a, setTimeout(() => a.classList.remove('is-lit'), duration));
  }
 }

 // Hover / focus pops the link cleanly
 links.forEach(a => {
  a.addEventListener('pointerenter', () => { clearTimeout(litTimers.get(a)); a.classList.add('is-lit'); });
  a.addEventListener('focus', () => { clearTimeout(litTimers.get(a)); a.classList.add('is-lit'); });
  a.addEventListener('pointerleave', () => a.classList.remove('is-lit'));
  a.addEventListener('blur', () => a.classList.remove('is-lit'));
 });

 // Watch the EXISTING floating Kanda avatar (#logo) — whenever it passes over
 // or visits a nav link (on its own or when dragged), that link reacts!
 let lastHit = -1;
 function checkAvatarProximity() {
  const av = document.getElementById('logo');
  if (av && av.style.position === 'fixed') {
   const br = av.getBoundingClientRect();
   const cx = br.left + br.width / 2;
   const cy = br.top + br.height / 2;
   let hitIdx = -1;
   for (let i = 0; i < links.length; i++) {
    const ar = links[i].getBoundingClientRect();
    if (cx > ar.left - 22 && cx < ar.right + 22 && cy > ar.top - 30 && cy < ar.bottom + 30) {
     hitIdx = i;
     break;
    }
   }
   if (hitIdx >= 0) {
    if (hitIdx !== lastHit) lightLink(links[hitIdx], 900);
    else {
     clearTimeout(litTimers.get(links[hitIdx]));
     litTimers.set(links[hitIdx], setTimeout(() => links[hitIdx].classList.remove('is-lit'), 900));
    }
   }
   lastHit = hitIdx;
  }
  if (!rm) requestAnimationFrame(checkAvatarProximity);
 }
 if (!rm) requestAnimationFrame(checkAvatarProximity);

 // Export a lightweight helper so kanda-avatar.js can occasionally aim for a nav link
 window.KandaNavTarget = {
  pick() {
   const a = links[Math.floor(Math.random() * links.length)];
   const r = a.getBoundingClientRect();
   if (!r.width || r.bottom < 0 || r.top > innerHeight) return null;
   return { el: a, cx: r.left + r.width / 2, cy: r.top + r.height / 2 };
  }
 };
})();
