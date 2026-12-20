/* Kanda IA signup sender, shared by the /ig/ inline form (and usable by the popup).
 * Sends every signup to the Kanda IA signup API on Cloudflare, which stores it in the D1 database.
 * No email dependency: a suspended mailbox can never lose a signup.
 * Preview pages (PREVIEW = true) never send anything anywhere.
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
})();
