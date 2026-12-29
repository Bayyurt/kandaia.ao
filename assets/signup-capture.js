/* Kanda IA signup sender, shared by the inline signup forms (homepage, newsletter, blog, /ig/, newsletter editions).
 * Sends every signup to the Kanda IA signup API on Cloudflare, which stores it in the D1 database.
 * No email dependency: a suspended mailbox can never lose a signup.
 * Preview pages (PREVIEW = true) never send anything anywhere.
 * Also handles every form[data-kanda-inline-signup]. Without JavaScript those forms post
 * (method="post") to the API, which redirects to /subscricao/obrigado/ or /subscricao/erro/.
 * No secrets in this file. */
(function(){
'use strict';
var API='https://kanda-api.pages.dev/api/signup';
var PREVIEW=false;/*KANDA_PREVIEW*/
function post(data){return fetch(API,{method:'POST',mode:'cors',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify(data)})
 .then(function(r){return r.text().then(function(t){var d;try{d=JSON.parse(t);}catch(_){d=null;}if(!r.ok||!d||d.success===false||d.success==='false')throw new Error('signup '+r.status);return d;});});}
function send(f){
 if(PREVIEW)return new Promise(function(r){setTimeout(r,500);});
 var data={email:f.email,nome:f.nome||'',pagina:f.pagina||location.pathname,origem:f.origem||'',_honey:''};
 return post(data).catch(function(){return new Promise(function(r){setTimeout(r,1200);}).then(function(){return post(data);});});
}
window.KandaCapture={send:send,preview:PREVIEW};

/* Inline forms */
var EMAIL=/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
function english(){var r=document.documentElement;return r.lang==='en'||r.getAttribute('data-lang')==='en';}
var T={bad:['Escreve um email válido.','Enter a valid email.'],wait:['A enviar…','Sending…'],err:['Não deu para enviar. Tenta outra vez.','Could not send. Try again.']};
function bind(f){
 if(f.__kandaBound)return;f.__kandaBound=true;
 var emailInp=f.querySelector('input[type=email]'),msg=f.querySelector('.nl-msg'),done=f.parentElement&&f.parentElement.querySelector('.nl-done'),btn=f.querySelector('button[type=submit]');
 if(!emailInp||!msg||!btn)return;
 function syncMsg(){if(msg.dataset.k&&T[msg.dataset.k])msg.textContent=T[msg.dataset.k][english()?1:0];}
 function say(k){msg.dataset.k=k||'';msg.textContent=k&&T[k]?T[k][english()?1:0]:'';}
 function syncLang(){
  emailInp.placeholder=english()?'name@email.com':'nome@email.com';
  var langField=f.querySelector('[data-kanda-lang]');if(langField)langField.value=english()?'en':'pt';
  syncMsg();
 }
 syncLang();
 new MutationObserver(syncLang).observe(document.documentElement,{attributes:true,attributeFilter:['lang','data-lang']});
 f.addEventListener('submit',function(e){
  e.preventDefault();
  var email=(emailInp.value||'').trim(),hp=(f.querySelector('[name=_honey]')||{}).value||'';
  if(!EMAIL.test(email)){emailInp.setAttribute('aria-invalid','true');say('bad');emailInp.focus();return;}
  emailInp.setAttribute('aria-invalid','false');
  if(hp){f.hidden=true;if(done)done.hidden=false;return;}
  btn.disabled=true;say('wait');
  send({nome:'',email:email,pagina:location.pathname,origem:f.dataset.origem||'inline'}).then(function(){
   try{localStorage.setItem('kanda-pop-done','1');}catch(_){}
   f.hidden=true;if(done)done.hidden=false;
  },function(){btn.disabled=false;say('err');});
 });
}
function init(){document.querySelectorAll('form[data-kanda-inline-signup]').forEach(bind);}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init);else init();
})();
