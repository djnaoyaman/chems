(function(){'use strict';
var root=document.querySelector('.reading-tools');if(!root||root.dataset.analyticsBound)return;root.dataset.analyticsBound='true';
var en=document.documentElement.lang==='en',share=root.querySelector('[data-share]'),copy=root.querySelector('[data-copy]'),status=root.querySelector('[role="status"]'),manual=root.querySelector('.manual-copy'),field=manual.querySelector('input');
var canonical=document.querySelector('link[rel="canonical"]'),url=canonical?canonical.href:location.origin+location.pathname;field.value=url;
var busy=false,operation=0;
function say(text){status.textContent=text;}
function fallback(){manual.hidden=false;field.focus();field.select();say(en?'Copy the selected address using your device’s copy command.':'選択されたURLを、お使いの端末のコピー操作でコピーしてください。');}
function completed(method){try{window.NaoyamanAnalytics&&window.NaoyamanAnalytics.track('share',{method:method,content_type:'music_guide'});}catch(_){}}
async function run(kind){
 if(busy)return;busy=true;share.disabled=copy.disabled=true;var id=++operation;
 try{
  if(kind==='native'&&navigator.share){await navigator.share({title:document.title,url:url});if(id!==operation)return;completed('native');say(en?'Share sheet closed.':'共有画面を閉じました。');}
  else{if(!navigator.clipboard||!navigator.clipboard.writeText)throw Error('unavailable');await navigator.clipboard.writeText(url);if(id!==operation)return;manual.hidden=true;completed('copy_link');say(en?'Link copied.':'リンクをコピーしました。');}
 }catch(error){
  if(id!==operation)return;
  if(error&&error.name==='AbortError'){say(en?'Sharing cancelled.':'共有をキャンセルしました。');}
  else if(kind==='native'&&navigator.share){busy=false;return run('copy');}
  else fallback();
 }finally{if(id===operation){busy=false;share.disabled=copy.disabled=false;}}
}
copy.addEventListener('click',function(){return run('copy');});
share.addEventListener('click',function(){return run('native');});
window.addEventListener('pagehide',function(){operation++;busy=false;share.disabled=copy.disabled=false;});
})();
