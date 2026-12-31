'use strict';
const root=document.documentElement;
const english=JSON.parse(document.getElementById('en-data').textContent);
const isEnglish=()=>root.lang==='en';
const translate=value=>isEnglish()&&Object.hasOwn(english,value)?english[value]:value;
const search=document.querySelector('#search');
const webQuery=document.querySelector('#web-query');
const launcher=document.querySelector('#launcher');
const cards=[...document.querySelectorAll('.card')];
const quickGrid=document.querySelector('#quick-grid');
const defaultQuick=[...quickGrid.children].map(link=>link.cloneNode(true));
if('scrollRestoration' in history)history.scrollRestoration='manual';
window.addEventListener('pageshow',()=>{
  if(location.hash==='#directory')history.replaceState(null,'',location.pathname+location.search);
  window.scrollTo({top:0,left:0,behavior:'instant'});
});
let category='全部',view='all',saved=new Set();
try{const value=JSON.parse(localStorage.getItem('webatlas:saved')||'[]');if(Array.isArray(value))saved=new Set(value);}catch{}

(function initTheme(){
  const key='fw.theme',button=document.querySelector('.theme-toggle');
  let theme='system';
  try{const stored=localStorage.getItem(key);if(stored==='light'||stored==='dark')theme=stored;}catch{}
  function apply(value){
    if(value==='system')root.removeAttribute('data-theme');else root.setAttribute('data-theme',value);
    button.title=isEnglish()?'Theme: '+({system:'System',light:'Light',dark:'Dark'}[value])+'. Click to change':'主题：'+({system:'跟随系统',light:'浅色',dark:'深色'}[value])+'，点击切换';
    button.setAttribute('aria-label',button.title);
  }
  apply(theme);
  document.addEventListener("webnav-language",()=>apply(theme));
  button.addEventListener('click',()=>{
    theme=theme==='system'?'light':theme==='light'?'dark':'system';apply(theme);
    try{localStorage.setItem(key,theme);}catch{}
  });
  window.addEventListener('storage',event=>{
    if(event.key===key){theme=event.newValue==='light'||event.newValue==='dark'?event.newValue:'system';apply(theme);}
  });
})();

(function initDate(){
  const label=document.querySelector('#today-label');
  const clock=document.querySelector('#clock');
  const updateClock=()=>clock.textContent=new Intl.DateTimeFormat('zh-CN',{hour:'2-digit',minute:'2-digit',hour12:false}).format(new Date());
  try{
    label.textContent=new Intl.DateTimeFormat('zh-CN',{month:'long',day:'numeric',weekday:'long'}).format(new Date());
  }catch{}
  updateClock();setInterval(updateClock,30000);
})();

function labelFor(card){return card.querySelector('h3').textContent.replace('↗','').trim();}
function destinationFor(card){return card.querySelector('.destination');}
function iconFor(url,name){
  const icon=document.createElement('span');icon.className='quick-icon';
  const image=document.createElement('img');
  image.src='https://www.google.com/s2/favicons?domain_url='+encodeURIComponent(new URL(url).origin)+'&sz=128';
  image.alt='';image.width=28;image.height=28;image.loading='lazy';image.referrerPolicy='no-referrer';
  const fallback=document.createElement('span');fallback.className='icon-fallback';fallback.textContent=name[0]?.toUpperCase()||'?';
  image.addEventListener('error',()=>{image.hidden=true;fallback.style.display='grid';});
  icon.append(image,fallback);return icon;
}
function bindDefaultIcons(){
  quickGrid.querySelectorAll('img').forEach(image=>{
    const fallback=()=>{image.hidden=true;image.nextElementSibling.style.display='grid';};
    image.addEventListener('error',fallback);
    if(image.complete&&!image.naturalWidth)fallback();
  });
}
function renderQuick(){
  const favorites=cards.filter(card=>saved.has(card.dataset.id)).slice(0,8);
  if(!favorites.length){
    quickGrid.replaceChildren(...defaultQuick.map(link=>link.cloneNode(true)));
    bindDefaultIcons();
    document.querySelector('#quick-note').textContent=translate('收藏常用网址后，这里会显示你的入口。');
    return;
  }
  const links=favorites.map(card=>{
    const target=destinationFor(card),name=labelFor(card);
    const link=document.createElement('a');link.className='quick-link';
    link.href=target.href;link.target='_blank';link.rel='noopener noreferrer';link.title=name;
    const title=document.createElement('span');title.className='quick-name';title.textContent=name;
    link.append(iconFor(target.href,name),title);return link;
  });
  quickGrid.replaceChildren(...links);
  document.querySelector('#quick-note').textContent=translate('你收藏的网站，随时从这里打开。');
}
// One stable choice per local calendar day; manual cycling never opens a site automatically.
(function initDailyPicks(){
  const rotation=JSON.parse(document.querySelector('#discovery-data').textContent);
  const localDay=()=>{const now=new Date();return Math.floor(Date.UTC(now.getFullYear(),now.getMonth(),now.getDate())/86400000);};
  for(const [prefix,pool] of [['project',rotation.projects],['explore',rotation.sites]]){
    if(!pool.length)continue;
    let day=localDay(),index=day%pool.length;
    function show(){
      const {url,name,description}=pool[index];
      const label=translate(name);
      document.querySelector('#'+prefix+'-link').href=url;
      document.querySelector('#'+prefix+'-name').textContent=label;
      document.querySelector('#'+prefix+'-description').textContent=translate(description);
      document.querySelector('#'+prefix+'-icon').replaceWith(Object.assign(iconFor(url,label),{id:prefix+'-icon'}));
    }
    function refreshDay(){
      const current=localDay();if(current===day)return;
      day=current;index=day%pool.length;show();
    }
    document.addEventListener('webnav-language',show);
    document.addEventListener('visibilitychange',refreshDay);
    setInterval(refreshDay,30000);
    const next=document.querySelector('#'+prefix+'-next');next.hidden=pool.length<2;
    next.addEventListener('click',()=>{index=(index+1+Math.floor(Math.random()*(pool.length-1)))%pool.length;show();});
    show();
  }
})();
function render(){
  const query=search.value.trim().toLowerCase();let count=0;
  for(const card of cards){
    const eligible=(category==='全部'||card.dataset.category===category)
      &&(!query||card.dataset.search.includes(query))
      &&(view==='all'||view==='featured'&&card.dataset.featured==='true'
        ||view==='apps'&&card.dataset.kind==='App'
        ||view==='saved'&&saved.has(card.dataset.id)
        ||view==='review'&&card.dataset.status==='review');
    card.hidden=!eligible;if(eligible)count++;
    const button=card.querySelector('.save');
    button.textContent=saved.has(card.dataset.id)?'★':'☆';
    button.setAttribute('aria-pressed',String(saved.has(card.dataset.id)));
  }
  document.querySelector('#result-count').textContent=isEnglish()?count+(count===1?' entry':' entries'):count+' 个条目';
  document.querySelector('#empty').hidden=count>0;
  document.querySelector('#section-title').textContent=translate(view==='review'?'待确认':category==='全部'?'网址目录':category);
  const note=document.querySelector('#view-note');
  note.hidden=view!=='saved'&&view!=='review';
  note.textContent=view==='review'?translate('仅代表检查异常，可能涉及登录或网络限制；点击卡片中的“检查说明”查看原因。'):translate('收藏保存在当前浏览器中。');
  document.querySelectorAll('[data-view]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.view===view)));
  const advanced={featured:['精选','Featured'],apps:['App','Apps'],review:['待确认','Review']};
  const more=document.querySelector('#filter-more-label');
  more.textContent=advanced[view]?.[isEnglish()?1:0]||(isEnglish()?'More filters':'更多筛选');
  document.querySelector('#filter-more').classList.toggle('active-filter',Boolean(advanced[view]));
  document.querySelector('[data-view="review"]').hidden=!cards.some(card=>card.dataset.status==='review');
  document.querySelectorAll('#categories button').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.category===category)));
}
function isWebAddress(value){
  return /^(https?:\/\/)/i.test(value)||/^(localhost|\d{1,3}(\.\d{1,3}){3})(:\d+)?(\/.*)?$/i.test(value)||/^[\w.-]+\.[a-z]{2,}(\/.*)?$/i.test(value);
}

const modeLabels={
 web:['网页','Web','搜索 Google，或输入网址…','Search Google or enter a URL','输入网址直接打开，关键词使用 Google 搜索','Open a URL or search Google'],
 video:['视频','Videos','搜索视频库…','Search VidNav','在 VidNav 筛选 YouTube 和哔哩哔哩视频','Filter YouTube and Bilibili videos in VidNav'],
 github:['GitHub','GitHub','查找开源项目…','Find open source projects','搜索 GitHub 仓库','Search GitHub repositories']
};
let searchMode='web';
try{
 const savedMode=localStorage.getItem('webnav.searchMode');
 if(Object.hasOwn(modeLabels,savedMode))searchMode=savedMode;
 else if(savedMode==='sites')localStorage.setItem('webnav.searchMode','web');
}catch{}
function refreshSearchMode(){
 const en=root.lang==='en'?1:0;
 for(const button of document.querySelectorAll('.search-modes button')){
  button.textContent=modeLabels[button.dataset.mode][en];
  button.setAttribute('aria-pressed',String(searchMode===button.dataset.mode));
 }
 webQuery.placeholder=modeLabels[searchMode][2+en];
 document.querySelector('.search-hint').textContent=modeLabels[searchMode][4+en];
}
document.querySelector('.search-modes').addEventListener('click',event=>{
 const button=event.target.closest('button');
 if(!button)return;
 searchMode=button.dataset.mode;
 try{localStorage.setItem('webnav.searchMode',searchMode)}catch{}
 refreshSearchMode();
 webQuery.focus();
});
refreshSearchMode();
launcher.addEventListener('submit',event=>{
  event.preventDefault();
  const value=webQuery.value.trim();if(!value)return;
  if(searchMode==='video'){
    const link=document.createElement('a');
    link.href='https://frankwang98.asia/VidNav/#'+new URLSearchParams({q:value.slice(0,120)});
    link.target='_blank';
    link.rel='noopener noreferrer';
    document.body.append(link);
    link.click();
    link.remove();
    return;
  }
  if(searchMode==='github'){
    window.open('https://github.com/search?'+new URLSearchParams({q:value,type:'repositories'}),'_blank','noopener,noreferrer');
    return;
  }
  const url=isWebAddress(value)?(/^https?:\/\//i.test(value)?value:'https://'+value):'https://www.google.com/search?q='+encodeURIComponent(value);
  window.open(url,'_blank','noopener,noreferrer');
});
search.addEventListener('input',render);
document.querySelector('#categories').addEventListener('click',event=>{
  const button=event.target.closest('button');if(!button)return;
  category=button.dataset.category;view='all';render();
});
document.querySelector('.filters').addEventListener('click',event=>{
  const button=event.target.closest('button');if(!button)return;
  view=button.dataset.view;category='全部';document.querySelector('#filter-more').open=false;render();
});
document.querySelector('.grid').addEventListener('click',event=>{
  const button=event.target.closest('.save');if(!button)return;
  const id=button.closest('.card').dataset.id;
  saved.has(id)?saved.delete(id):saved.add(id);
  try{localStorage.setItem('webatlas:saved',JSON.stringify([...saved]));}catch{}
  render();renderQuick();
});
document.addEventListener('keydown',event=>{
  if(event.key==='/'&&!['INPUT','TEXTAREA','SELECT'].includes(document.activeElement.tagName)){
    if (!document.querySelector('#atlas-view').hidden) { event.preventDefault();webQuery.focus(); }
  }
  if(event.key==='Escape'&&document.activeElement===search){
    search.value='';render();
  }
});
window.addEventListener('storage',event=>{
  if(event.key!=='webatlas:saved')return;
  try{const value=JSON.parse(event.newValue||'[]');saved=new Set(Array.isArray(value)?value:[]);}catch{saved=new Set();}
  render();renderQuick();
});
const personalKey='webatlas:personal:v1';
let personalLinks=[],editingId=null;
const baseCards=cards.slice(),dialog=document.querySelector('#link-dialog'),form=document.querySelector('#link-form');
for(const card of baseCards)card.querySelector('.monogram')?.replaceWith(iconFor(destinationFor(card).href,labelFor(card)));
document.querySelector('#import-trigger').addEventListener('click',()=>{document.querySelector('#directory-manage').open=false;document.querySelector('#import-links').click();});
document.addEventListener('click',event=>document.querySelectorAll('.directory-menu[open]').forEach(menu=>{if(!menu.contains(event.target))menu.open=false;}));
function normalizePersonal(value){
  if(!value||typeof value!=='object')throw Error(translate('网址条目格式不正确。'));
  const name=String(value.name||'').trim(),category=String(value.category||'我的网址').trim();
  if(!name||name.length>80||!category||category.length>40)throw Error(translate('请填写名称（80 字以内）和分类（40 字以内）。'));
  let raw=String(value.url||'').trim();
  if(!raw||raw.length>2048)throw Error(translate('请填写有效的网址。'));
  if(!/^[a-z][a-z0-9+.-]*:/i.test(raw))raw='https://'+raw;
  const url=new URL(raw);
  if(!['https:','http:'].includes(url.protocol)||url.username||url.password)throw Error(translate('只支持不包含账号密码的 HTTP / HTTPS 网址。'));
  return {id:typeof value.id==='string'&&/^local-[\w-]+$/.test(value.id)?value.id:'local-'+crypto.randomUUID(),name,url:url.href,category,description:String(value.description||'').slice(0,300)};
}
function localMessage(text){const node=document.querySelector('#local-message');node.textContent=text;node.hidden=false;}
function readPersonal(){
  try{const value=JSON.parse(localStorage.getItem(personalKey)||'[]');if(!Array.isArray(value)||value.length>500)throw Error();personalLinks=value.map(normalizePersonal);}
  catch{personalLinks=[];localMessage(translate('本地数据无法读取，请用备份导入恢复。'));}
}
function persistPersonal(next){
  try{localStorage.setItem(personalKey,JSON.stringify(next));personalLinks=next;rebuildPersonal();return true;}
  catch{localMessage(translate('保存失败：浏览器存储不可用或空间已满。'));return false;}
}
function rebuildPersonal(){
  document.querySelectorAll('.card[data-local]').forEach(card=>card.remove());
  cards.splice(0,cards.length,...baseCards);
  const grid=document.querySelector('.grid');
  for(const item of personalLinks){
    const card=document.createElement('article');card.className='card';card.dataset.local='true';
    Object.assign(card.dataset,{id:item.id,category:item.category,kind:'网站',status:'unchecked',featured:'false',search:(item.name+' '+item.description+' '+item.category+' '+item.url).toLowerCase()});
    const top=document.createElement('div');top.className='card-top';
    const save=document.createElement('button');save.className='save';save.type='button';save.setAttribute('aria-label',(isEnglish()?'Save ':'收藏 ')+item.name);
    top.append(iconFor(item.url,item.name));
    const link=document.createElement('a');link.className='destination';link.href=item.url;link.target='_blank';link.rel='noopener noreferrer';
    const title=document.createElement('h3');title.textContent=item.name+' ';
    const arrow=document.createElement('span');arrow.className='card-arrow';arrow.setAttribute('aria-hidden','true');arrow.textContent='↗';
    title.append(arrow);link.append(title);top.append(link,save);
    const description=document.createElement('p');description.textContent=item.description;
    const bottom=document.createElement('div');bottom.className='card-bottom';bottom.textContent=item.category==='我的网址'?translate(item.category):translate(item.category)+' · '+translate('我的网址');
    const actions=document.createElement('div');actions.className='personal-actions';
    for(const [action,label] of [['edit','编辑'],['delete','删除']]){const button=document.createElement('button');button.type='button';button.dataset.personalAction=action;button.textContent=translate(label);actions.append(button);}
    card.append(top,description,bottom,actions);grid.append(card);cards.push(card);
  }
  const categories=[...new Set(cards.map(card=>card.dataset.category))];
  const nav=document.querySelector('#categories');nav.replaceChildren();
  for(const name of ['全部',...categories]){
    const button=document.createElement('button');button.type='button';button.dataset.category=name;
    const count=document.createElement('span');
    count.textContent=String(name==='全部'?cards.length:cards.filter(card=>card.dataset.category===name).length);
    button.append(translate(name)+' ',count);nav.append(button);
  }
  const options=document.querySelector('#category-options');options.replaceChildren();
  for(const name of categories){const option=document.createElement('option');option.value=translate(name);options.append(option);}
  if(!categories.includes(category))category='全部';
  render();renderQuick();
}
function openEditor(item){
  editingId=item?.id||null;form.reset();
  for(const key of ['name','url','category','description'])form.elements[key].value=key==='category'?translate(item?.category||'我的网址'):(item?.[key]||'');
  document.querySelector('#link-form-title').textContent=item?translate('编辑我的网址'):translate('添加我的网址');
  document.querySelector('#form-error').textContent='';dialog.showModal();
}
document.querySelector('#add-link').addEventListener('click',()=>openEditor());
document.querySelector('#cancel-link').addEventListener('click',()=>dialog.close());
form.addEventListener('submit',event=>{
  event.preventDefault();
  try{
    const fields=Object.fromEntries(new FormData(form));
    fields.category=[...new Set(['我的网址',...cards.map(card=>card.dataset.category)])].find(name=>translate(name)===fields.category)||fields.category;
    const item=normalizePersonal({...fields,id:editingId});
    if(cards.some(card=>card.dataset.id!==editingId&&destinationFor(card).href===item.url))throw Error(translate('这个网址已经在目录中了。'));
    if(!editingId&&personalLinks.length>=500)throw Error(translate('最多保存 500 个个人网址。'));
    const next=editingId?personalLinks.map(x=>x.id===editingId?item:x):[...personalLinks,item];
    if(persistPersonal(next)){dialog.close();localMessage(translate('已保存到此浏览器。'));}
  }catch(error){document.querySelector('#form-error').textContent=error.message;}
});
document.querySelector('.grid').addEventListener('click',event=>{
  const button=event.target.closest('[data-personal-action]');if(!button)return;
  const id=button.closest('.card').dataset.id,item=personalLinks.find(x=>x.id===id);
  if(button.dataset.personalAction==='edit')openEditor(item);
  else if(confirm(isEnglish()?'Delete “'+item.name+'”? Built-in websites will not be affected.':'删除“'+item.name+'”？默认目录不受影响。')){if(persistPersonal(personalLinks.filter(x=>x.id!==id))){saved.delete(id);try{localStorage.setItem('webatlas:saved',JSON.stringify([...saved]));}catch{}renderQuick();localMessage(translate('已删除个人网址。'));}}
});
document.querySelector('#export-links').addEventListener('click',()=>{
  document.querySelector('#directory-manage').open=false;
  const data={format:'webatlas',version:1,links:personalLinks,saved:[...saved]};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download='webatlas-backup.json';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
});
document.querySelector('#import-links').addEventListener('change',async event=>{
  const file=event.target.files[0];if(!file)return;
  try{
    if(file.size>2*1024*1024)throw Error(translate('备份文件不能超过 2 MB。'));
    const data=JSON.parse(await file.text());
    if(data.format!=='webatlas'||data.version!==1||!Array.isArray(data.links)||data.links.length>500)throw Error(translate('请选择 WebAtlas 导出的 JSON 备份。'));
    const incoming=data.links.map(normalizePersonal),seen=new Set(cards.map(c=>destinationFor(c).href)),ids=new Set(personalLinks.map(x=>x.id)),next=personalLinks.slice();
    for(const item of incoming){if(seen.has(item.url))continue;if(ids.has(item.id))item.id='local-'+crypto.randomUUID();seen.add(item.url);ids.add(item.id);next.push(item);}
    if(next.length>500)throw Error(translate('合并后超过 500 个个人网址。'));
    if(!persistPersonal(next))return;
    if(Array.isArray(data.saved)){const valid=new Set(cards.map(c=>c.dataset.id));for(const id of data.saved)if(valid.has(id))saved.add(id);try{localStorage.setItem('webatlas:saved',JSON.stringify([...saved]));}catch{}}
    render();renderQuick();localMessage(translate('已合并导入，重复网址自动跳过，默认目录保持不变。'));
  }catch(error){localMessage(translate('导入失败：')+error.message);}
  finally{event.target.value='';}
});
window.addEventListener('storage',event=>{if(event.key===personalKey){readPersonal();rebuildPersonal();}});
readPersonal();rebuildPersonal();
