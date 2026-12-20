/* Kanda IA signup sender, shared by the /ig/ inline form (and usable by the popup).
 * BACKUP = '' keeps today's behaviour: post straight to FormSubmit (-> info@kandaia.ao).
 * After the Cloudflare Worker is deployed, set BACKUP to its URL. Then:
 *   1) POST to the Worker, which stores the signup in D1 and forwards a copy to FormSubmit;
 *   2) if the Worker fails, fall back to FormSubmit directly.
 * Preview pages (PREVIEW = true) never send anything anywhere.
 * No secrets in this file. */
(function(){
'use strict';
var FORMSUBMIT='https://formsubmit.co/ajax/info@kandaia.ao',SUBJ='Nova inscrição comunidade Kanda IA';
var BACKUP='';
var PREVIEW=false;/*KANDA_PREVIEW*/
function post(url,data){return fetch(url,{method:'POST',mode:'cors',headers:{'Content-Type':'application/json','Accept':'application/json'},body:JSON.stringify(data)})
 .then(function(r){return r.text().then(function(t){var d;try{d=JSON.parse(t);}catch(_){d=null;}if(!r.ok||!d||d.success===false||d.success==='false')throw new Error('signup '+r.status);return d;});});}
function send(f){
 if(PREVIEW)return new Promise(function(r){setTimeout(r,500);});
 var data={nome:f.nome||'',email:f.email,pagina:f.pagina||location.pathname,origem:f.origem||'',_subject:SUBJ,_template:'table',_captcha:'false',_honey:''};
 var direct=function(){return post(FORMSUBMIT,data).catch(function(){return new Promise(function(r){setTimeout(r,1200);}).then(function(){return post(FORMSUBMIT,data);});});};
 if(!BACKUP)return direct();
 return post(BACKUP,data).catch(direct);
}
window.KandaCapture={send:send,preview:PREVIEW};
})();
