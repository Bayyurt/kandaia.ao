
(function(){
 'use strict';
 const nav = document.querySelector('header.top .nav');
 if (!nav) return;
 const links = Array.from(nav.querySelectorAll('a'));
 if (!links.length) return;
 links.forEach((a, i) => a.dataset.i = String(i));
 const rm = matchMedia('(prefers-reduced-motion: reduce)').matches;
 const COLORS = ['#ff48b0', '#ffe800', '#0078bf'];

 // Create the living mini Kanda three-ink knot inside the nav
 const buddy = document.createElement('span');
 buddy.className = 'nav-buddy';
 buddy.setAttribute('aria-hidden', 'true');
 const logoSvg = document.querySelector('header.top .logo svg');
 buddy.innerHTML = logoSvg ? logoSvg.outerHTML : '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9" fill="#ffe800"/></svg>';
 nav.appendChild(buddy);

 let idx = 0;
 let userHover = false;
 let timer = 0;

 function spawnEcho(x, y, c) {
  if (rm) return;
  const e = document.createElement('span');
  e.className = 'nav-echo';
  e.style.left = x + 'px';
  e.style.top = y + 'px';
  e.style.background = c;
  nav.appendChild(e);
  setTimeout(() => e.remove(), 650);
 }

 function jumpTo(i, isAuto) {
  idx = (i + links.length) % links.length;
  const a = links[idx];
  const nr = nav.getBoundingClientRect();
  const ar = a.getBoundingClientRect();
  const tx = (ar.left - nr.left) + ar.width / 2;
  const ty = (ar.top - nr.top) - 3;

  // Drop 3 Riso ink echoes from previous position
  const px = parseFloat(buddy.style.left) || tx;
  const py = parseFloat(buddy.style.top) || ty;
  if (isAuto || Math.abs(px - tx) > 8) {
   [0.25, 0.55, 0.8].forEach((t, k) => {
    setTimeout(() => spawnEcho(px + (tx - px) * t, py + (ty - py) * t - Math.sin(t * Math.PI) * 14, COLORS[k]), k * 65);
   });
  }

  buddy.style.left = tx + 'px';
  buddy.style.top = ty + 'px';
  buddy.classList.remove('hop');
  void buddy.offsetWidth;
  buddy.classList.add('hop');

  links.forEach((l, k) => l.classList.toggle('is-lit', k === idx));
 }

 function schedule() {
  clearTimeout(timer);
  if (rm) return;
  timer = setTimeout(() => {
   if (!userHover && !document.hidden) jumpTo(idx + 1, true);
   schedule();
  }, 2100);
 }

 links.forEach((a, i) => {
  a.addEventListener('pointerenter', () => { userHover = true; jumpTo(i, false); });
  a.addEventListener('focus', () => { userHover = true; jumpTo(i, false); });
  a.addEventListener('pointerleave', () => { userHover = false; });
  a.addEventListener('blur', () => { userHover = false; });
 });

 // Also react if the visitor drags the BIG floating Kanda avatar over a nav button!
 const bigAv = document.getElementById('logo');
 if (bigAv) {
  document.addEventListener('pointermove', () => {
   if (!bigAv.classList.contains('free')) return;
   const br = bigAv.getBoundingClientRect();
   const cx = br.left + br.width / 2, cy = br.top + br.height / 2;
   links.forEach((a, i) => {
    const ar = a.getBoundingClientRect();
    if (cx > ar.left - 16 && cx < ar.right + 16 && cy > ar.top - 24 && cy < ar.bottom + 24) {
     jumpTo(i, false);
    }
   });
  }, {passive: true});
 }

 addEventListener('resize', () => jumpTo(idx, false));
 requestAnimationFrame(() => { jumpTo(0, false); schedule(); });
})();
