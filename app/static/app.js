'use strict';
const $ = (s, root=document) => root.querySelector(s);
const esc = v => String(v ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const CATEGORIES=['Логика','Технологии','Обучение','Приключение','Детектив','Фантастика','Мистика'];
const state = {user:null, demo:false, quests:[], mine:[], runs:[], category:'Все квесты', search:'', editor:null, pendingCode:null, authMode:'login', dirty:false, aiDraft:null, aiStatus:null, aiHistory:[]};
let toastTimer, navigationId=0;
const modal = $('#modal');

async function api(path, {method='GET', body}={}) {
  const res = await fetch('/api'+path, {method, credentials:'same-origin', headers:body ? {'Content-Type':'application/json'} : {}, body:body ? JSON.stringify(body):undefined});
  if (res.status===204) return null;
  let data; try {data=await res.json();} catch {throw new Error('Сервер временно недоступен. Повторите запрос.');}
  if (!res.ok) {
    let message = data.detail;
    if (Array.isArray(message)) message = 'Проверьте поля: '+message.map(x=>x.loc.slice(1).join('.')).join(', ');
    const error = new Error(message || 'Не удалось выполнить запрос'); error.status=res.status; throw error;
  }
  return data;
}
function toast(message){$('#toast').textContent=message;$('#toast').classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>$('#toast').classList.remove('show'),4000);}
function go(route){if(location.hash==='#'+route) navigate();else location.hash=route;}
function empty(title, text, action=''){return `<div class="empty"><span class="big-icon">✳</span><h2>${esc(title)}</h2><p>${esc(text)}</p>${action}</div>`;}
function btn(text, action, attrs='', style=''){return `<button type="button" class="btn ${style}" data-action="${action}" ${attrs}>${text}</button>`;}
function pageHead(title, subtitle, actions=''){return `<div class="page-head"><div><h1>${esc(title)}</h1><p>${esc(subtitle)}</p></div><div class="head-actions">${actions}</div></div>`;}
function metric(value,label,icon){return `<div class="metric"><span class="metric-icon">${icon}</span><div><strong>${esc(value)}</strong><small>${esc(label)}</small></div></div>`;}
function progress(current,total){return `<div class="progress-bar"><span style="width:${total?Math.round(current/total*100):0}%"></span></div><div class="progress-caption"><span>Пройдено ${current} из ${total}</span><span>${total?Math.round(current/total*100):0}%</span></div>`;}

const heroArt=`<svg viewBox="0 0 330 230" fill="none" aria-hidden="true"><ellipse cx="173" cy="122" rx="125" ry="69" stroke="#77668d" stroke-dasharray="4 6" transform="rotate(-22 173 122)"/><ellipse cx="173" cy="122" rx="110" ry="98" stroke="#645677" opacity=".55" transform="rotate(28 173 122)"/><path d="M77 164C132 164 112 57 164 57S187 163 249 138" stroke="#b6a0d4" stroke-width="2" stroke-dasharray="5 5"/><g transform="translate(128 80) rotate(-12)"><rect width="90" height="104" rx="15" fill="#8b70b0"/><rect x="-4" y="-6" width="90" height="104" rx="15" fill="#ccb8eb"/><rect x="11" y="11" width="60" height="67" rx="8" fill="#aa90ce"/><path d="M30 42c0-15 24-15 24 0 0 7-12 8-12 17" stroke="#f2eafb" stroke-width="5" stroke-linecap="round"/><circle cx="42" cy="68" r="3" fill="#f2eafb"/></g><circle cx="77" cy="164" r="17" fill="#dafa78"/><path d="m70 164 5 5 9-11" stroke="#414a27" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><circle cx="164" cy="57" r="10" fill="#c6a9ec"/><circle cx="249" cy="138" r="15" fill="#efd4a7"/><path d="m249 131 2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="#836e51"/><path d="m267 53 3 8 8 3-8 3-3 8-3-8-8-3 8-3z" fill="#dafa78"/><circle cx="53" cy="82" r="4" fill="#9d82be"/><circle cx="246" cy="202" r="3" fill="#9d82be"/><path d="m109 27 2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="#9d82be"/></svg>`;
function artwork(category,id=0){
  if(category==='Логика')return `<svg viewBox="0 0 350 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="a${id}" x2="1" y2="1"><stop stop-color="#b9acd8"/><stop offset="1" stop-color="#d8cde9"/></linearGradient></defs><rect width="350" height="180" fill="url(#a${id})"/><circle cx="260" cy="33" r="72" fill="#f5ebff" opacity=".22"/><circle cx="67" cy="160" r="67" stroke="#e9def7" opacity=".4" fill="none"/><path d="M50 156h254" stroke="#a995c0"/><path d="m106 155 18-51h103l19 51" fill="#9f8bb5"/><rect x="137" y="84" width="80" height="68" rx="3" fill="#e6d9ef"/><path d="M129 85a48 48 0 0 1 96 0z" fill="#67547d"/><path d="M141 84a36 36 0 0 1 72 0z" fill="#8f78ab"/><path d="m178 39 1-14 40-12 5 13-38 16" fill="#59476d"/><rect x="170" y="118" width="15" height="34" rx="7" fill="#9e87b6"/><path d="m180 35 25-8" stroke="#cab8dc" stroke-width="5"/><circle cx="59" cy="56" r="3" fill="#f3e8ff"/><path d="m276 96 2 6 6 2-6 2-2 6-2-6-6-2 6-2z" fill="#f8eaca"/><circle cx="246" cy="63" r="3" fill="#f6e8fd"/></svg>`;
  if(category==='Технологии')return `<svg viewBox="0 0 350 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="350" height="180" fill="#b7d1ca"/><circle cx="60" cy="30" r="95" fill="#d7e8e2" opacity=".45"/><path d="M0 143h350M278 0v180M65 0v180" stroke="#cce1da"/><rect x="100" y="38" width="152" height="103" rx="9" fill="#54796e"/><rect x="109" y="47" width="134" height="83" rx="3" fill="#324f49"/><path d="m134 72 10 8-10 8m25 0h25" stroke="#d5eba0" stroke-width="4" fill="none" stroke-linecap="round"/><path d="M120 105h42m10 0h36" stroke="#90b4a7" stroke-width="3"/><path d="m113 141-17 13h161l-16-13" fill="#789e90"/><path d="M158 144h35" stroke="#bcd6cd" stroke-width="3"/><rect x="260" y="68" width="20" height="37" rx="4" fill="#dfe9ba"/><path d="m266 84 4 5 5-10" stroke="#6e8b64" stroke-width="2" fill="none"/><circle cx="79" cy="90" r="8" fill="#dfedbe"/><path d="M79 85v10m-5-5h10" stroke="#849d72" stroke-width="2"/></svg>`;
  return `<svg viewBox="0 0 350 180" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><rect width="350" height="180" fill="#e7caaa"/><circle cx="286" cy="19" r="90" fill="#f3e2cc" opacity=".6"/><path d="M52 147h248" stroke="#c9ab8b"/><g transform="rotate(-10 150 100)"><rect x="111" y="31" width="100" height="120" rx="6" fill="#ad8766"/><rect x="105" y="25" width="100" height="120" rx="6" fill="#f8ecda"/><path d="M122 47h47m-47 13h65m-65 13h58m-58 13h64m-64 13h35m-35 13h53" stroke="#cbb395" stroke-width="3"/></g><circle cx="219" cy="89" r="32" fill="#f3e7d6" fill-opacity=".6" stroke="#8f7260" stroke-width="8"/><path d="m241 113 24 30" stroke="#765c4d" stroke-width="11" stroke-linecap="round"/><path d="m72 48 3 7 7 3-7 3-3 7-3-7-7-3 7-3z" fill="#fff1d2"/><path d="m272 67 2 4 4 2-4 2-2 4-2-4-4-2 4-2z" fill="#a6876b"/></svg>`;
}

function account(){
  $('#account').innerHTML=state.user?`<div class="account"><span class="avatar">${esc(state.user.name.slice(0,2).toUpperCase())}</span><span class="account-name">${esc(state.user.name)}<small>Автор и исследователь</small></span><button class="logout" data-action="logout">Выйти</button></div>`:btn('Войти','auth','','btn-dark');
}
async function refresh(){
  state.quests=await api('/quests');
  if(state.user){
    try {[state.mine,state.runs]=await Promise.all([api('/author/quests'),api('/runs')]);}
    catch(e){if(e.status===401){state.user=null;state.mine=[];state.runs=[];}else throw e;}
  }
  $('#catalog-count').textContent=state.quests.length;account();
}
function catalog(){
  const completed=state.runs.filter(r=>r.finished).length;
  return `${pageHead('Любопытство — ваш главный ключ','Новые истории, неожиданные задачи и маленькие открытия каждый день.',btn('Ввести код','join')+`<a href="#new" class="btn btn-primary"><span class="plus">＋</span> Создать квест</a>`)}
    <section class="hero"><div class="hero-copy"><div class="eyebrow">Место, где идеи становятся приключениями</div><h2>У каждой истории<br>есть свой секрет.</h2><p>Свяжите улики, проверьте показания и дойдите до правды.<br>Или придумайте своё расследование вместе с ИИ.</p><div class="hero-actions">${btn('Найти своё приключение','explore','','btn-lime')}<span class="hero-note">Без установки приложений</span></div></div><div class="hero-art">${heroArt}</div></section>
    <section class="metrics" aria-label="Ваша статистика">${metric(state.quests.length,'Квестов для открытия','◈')}${metric(state.runs.length,'Начато приключений','◎')}${metric(completed,'Историй пройдено','✳')}</section>
    <section id="catalog-section"><div class="section-top"><div><h2>Выберите свою историю</h2><p>Каждый правильный ответ открывает что-то новое.</p></div><label class="search"><span aria-hidden="true">⌕</span><input id="search" type="search" placeholder="Найти квест…" aria-label="Поиск квестов" value="${esc(state.search)}"></label></div>
    <div class="filters" aria-label="Категории">${['Все квесты',...CATEGORIES].map(c=>`<button class="chip ${state.category===c?'active':''}" data-action="category" data-category="${c}" aria-pressed="${state.category===c}">${c}</button>`).join('')}</div><div class="grid" id="quest-grid">${catalogCards()}</div></section>
    <section class="guide"><span class="guide-icon">✧</span><div><h3>Ваша идея заслуживает собственного квеста.</h3><p>Добавьте задания, придумайте подсказки и пригласите участников по коду.</p></div><a class="btn" href="#new">Открыть мастерскую</a></section>`;
}
function catalogCards(){
  const list=state.quests.filter(q=>(state.category==='Все квесты'||q.category===state.category)&&(q.title+' '+q.description).toLocaleLowerCase().includes(state.search.toLocaleLowerCase()));
  if(!list.length)return empty('Пока ничего не нашлось','Попробуйте другую категорию или создайте первый квест.');
  return list.map(q=>`<article class="quest-card"><div class="card-art">${storyArt(q.code)||artwork(q.category,q.id)}<span class="level">${q.step_count} ${q.step_count===1?'этап':q.step_count<5?'этапа':'этапов'}</span></div><div class="card-body"><div class="card-meta"><span class="category-tag">${esc(q.category)}</span><span class="time">◷ ${q.minutes} мин</span></div><h3>${esc(q.title)}</h3><p>${esc(q.description)}</p></div><div class="card-foot"><span class="tiny-avatars"><span class="dots-avatar">${esc(q.author.slice(0,1))}</span>${q.players} участников</span>${btn(state.runs.some(r=>r.quest_id===q.id)?'Продолжить':'Начать квест','start',`data-code="${esc(q.code)}"`,'btn-primary')}</div></article>`).join('');
}
function author(){return `${pageHead('Моя мастерская','Здесь ваши идеи превращаются в истории, которые хочется пройти.',`<a href="#new" class="btn btn-primary"><span class="plus">＋</span> Новый квест</a>`)}<div class="metrics">${metric(state.mine.length,'Создано квестов','▦')}${metric(state.mine.filter(q=>q.published&&!q.archived).length,'Опубликовано','✧')}${metric(state.mine.reduce((s,q)=>s+q.players,0),'Участников','◎')}</div><div class="author-list">${state.mine.length?state.mine.map(q=>`<article class="author-row"><span class="quest-initial">${q.category==='Логика'?'◈':q.category==='Технологии'?'⌘':'✳'}</span><div><h3>${esc(q.title)}</h3><p><span class="badge ${q.archived?'gray':q.published?'green':''}">${q.archived?'В архиве':q.published?'Опубликован':'Черновик'}</span><span>${q.step_count} заданий</span><span>${q.players} участников</span>${q.published?`<span class="code">${esc(q.code)}</span>`:''}</p></div><div class="row-actions"><a class="btn" href="#edit/${q.id}">${q.published?'Посмотреть':'Редактировать'}</a><a class="btn" href="#results/${q.id}">Результаты</a>${q.published?btn('Код','copycode',`data-code="${esc(q.code)}"`):btn('Удалить','delete',`data-id="${q.id}"`,'btn-danger')}</div></article>`).join(''):empty('Здесь появится ваш первый квест','Начните с одной идеи и нескольких хороших вопросов.',`<a href="#new" class="btn btn-primary">Создать квест</a>`)}</div>`;}
function runs(){return `${pageHead('Мои прохождения','Каждая разгадка сохраняется. Продолжайте с того места, где остановились.',btn('Ввести код','join'))}<div class="grid">${state.runs.length?state.runs.map(r=>`<article class="run-card"><span class="badge ${r.finished?'green':''}">${r.finished?'Завершён':'В процессе'}</span><h3>${esc(r.title)}</h3><p>${esc(r.category)} · ${r.score} баллов</p>${progress(r.current,r.total)}<a class="btn ${r.finished?'':'btn-primary'}" href="#play/${r.id}">${r.finished?'Посмотреть итог':'Продолжить приключение'}</a></article>`).join(''):empty('Первая история ещё впереди','Выберите квест из каталога или введите код от автора.',`<a href="#catalog" class="btn btn-primary">Исследовать квесты</a>`)}</div>`;}

function newEditor(){return {id:null,title:'',description:'',prologue:'',epilogue:'',category:'Детектив',minutes:15,steps:[{title:'',question:'',answer:'',hint:'',reveal:''}],published:false};}
function field(label,name,value,options={}){
  const disabled=state.editor?.published?'disabled':'';
  const attributes=`name="${name}" ${disabled} ${options.required===false?'':'required'} ${options.max?`maxlength="${options.max}"`:''}`;
  const control=options.textarea?`<textarea ${attributes}>${esc(value)}</textarea>`:`<input ${attributes} type="${options.type||'text'}" value="${esc(value)}" ${options.type==='number'?'min="1" max="180"':''}>`;
  return `<label class="field">${label}${control}${options.note?`<small>${options.note}</small>`:''}</label>`;
}
function editorView(){const q=state.editor;return `<a class="back" href="#author">‹ Моя мастерская</a>${pageHead(q.id?(q.published?'Ваш опубликованный квест':'Продолжим историю'):'Начнём новую историю',q.published?'Квест доступен игрокам. Его содержание зафиксировано.':'Задайте направление, а затем соберите маршрут из заданий.',q.published?btn('Создать копию','duplicate',`data-id="${q.id}"`)+`<a href="#results/${q.id}" class="btn btn-primary">Результаты</a>`:'')}
    ${q.published?`<div class="notice">Код приглашения: <strong class="code">${esc(q.code)}</strong>. Публикация добавляет квест в общий каталог. Для изменений создайте копию.${btn(q.archived?'Вернуть в каталог':'Убрать в архив','archive',`data-id="${q.id}"`,'btn-quiet')}</div>`:''}
    <div class="editor-layout"><form id="editor-form"><section class="panel"><h2>Обложка истории</h2><p class="intro">Помогите игрокам понять, какое приключение их ждёт.</p>${field('Название квеста','title',q.title,{max:100})}${field('Описание','description',q.description,{textarea:true,max:2000})}${field('Завязка истории','prologue',q.prologue||'',{textarea:true,max:6000,required:false,note:'Персонаж, ситуация и цель игрока. Показывается при начале прохождения.'})}${field('Развязка','epilogue',q.epilogue||'',{textarea:true,max:6000,required:false,note:'Объяснение тайны. Игрок увидит этот текст только после последнего ответа.'})}<div class="field-row"><label class="field">Категория<select name="category" ${q.published?'disabled':''}>${CATEGORIES.map(c=>`<option ${q.category===c?'selected':''}>${c}</option>`).join('')}</select></label>${field('Примерное время, минут','minutes',q.minutes,{type:'number'})}</div></section>
    ${q.steps.map((s,i)=>`<section class="panel step-panel"><div class="step-head"><h3><span class="step-tag">${String(i+1).padStart(2,'0')}</span>Задание</h3>${q.published?'':`<div class="step-tools">${i?`<button type="button" class="icon-btn" data-action="move-step" data-index="${i}" data-direction="-1" aria-label="Переместить задание ${i+1} выше">⌃</button>`:''}${i<q.steps.length-1?`<button type="button" class="icon-btn" data-action="move-step" data-index="${i}" data-direction="1" aria-label="Переместить задание ${i+1} ниже">⌄</button>`:''}${q.steps.length>1?`<button type="button" class="icon-btn" data-action="remove-step" data-index="${i}" aria-label="Удалить задание ${i+1}">×</button>`:''}</div>`}</div>${field('Название этапа',`s${i}.title`,s.title,{max:100})}${field('Текст задания',`s${i}.question`,s.question,{textarea:true,max:4000})}${field('Правильный ответ',`s${i}.answer`,s.answer,{max:200,note:'Регистр, лишние пробелы и различие е/ё не влияют на проверку. Знаки препинания учитываются.'})}${field('Подсказка',`s${i}.hint`,s.hint,{required:false,textarea:true,max:1000,note:'Необязательно. Использование подсказки уменьшает результат на 20 баллов.'})}${field('Улика после верного ответа',`s${i}.reveal`,s.reveal||'',{required:false,textarea:true,max:2500,note:'Что удалось узнать и почему нужно двигаться дальше. Сохраняется в журнале игрока.'})}</section>`).join('')}
    ${q.published?'':`<div class="editor-bottom">${btn('＋ Добавить задание','add-step')}<div><button class="btn" type="submit">Сохранить черновик</button>${btn('Опубликовать','publish','','btn-primary')}</div></div><p class="small-note" style="margin-top:16px">От 1 до 30 заданий. После публикации квест появится в общем каталоге; редактирование будет доступно через копию.</p>`}</form>
    <aside class="editor-tip"><div class="eyebrow">Маленькая подсказка автору</div><h3>Хороший квест —<br>это цепочка открытий.</h3><p>Начните с простого задания. Дайте игроку почувствовать первый успех, затем постепенно усложняйте маршрут.</p><p>Для текстового ответа задавайте точную формулировку: «одно слово» или «введите число».</p><p><strong>100 баллов</strong> за этап.<br><strong>−10</strong> за ошибку.<br><strong>−20</strong> за подсказку.<br>Итог не опускается ниже нуля.</p></aside></div>`;}
function readEditor(){
  const data=new FormData($('#editor-form'));
  Object.assign(state.editor,{title:data.get('title'),description:data.get('description'),prologue:data.get('prologue')||'',epilogue:data.get('epilogue')||'',category:data.get('category'),minutes:Number(data.get('minutes'))});
  state.editor.steps=state.editor.steps.map((s,i)=>Object.fromEntries(['title','question','answer','hint','reveal'].map(k=>[k,data.get(`s${i}.${k}`)||''])));
}
async function saveEditor(){
  readEditor();const {title,description,prologue,epilogue,category,minutes,steps,id}=state.editor;
  const result=await api('/author/quests'+(id?'/'+id:''),{method:id?'PUT':'POST',body:{title,description,prologue,epilogue,category,minutes,steps}});
  state.editor.id=result.id;state.editor.code=result.code;state.dirty=false;await refresh();return result;
}
function playView(r){
  if(r.finished)return `<a class="back" href="#runs">‹ Мои прохождения</a><section class="panel finish"><div class="finish-icon">✳</div><div class="eyebrow muted">Кажется, это была хорошая история</div><h1 style="margin-top:17px">Дело закрыто.</h1><p>Вы прошли квест «${esc(r.title)}».<br>Каждый ответ был шагом к этой разгадке.</p>${r.epilogue?`<div class="epilogue">${esc(r.epilogue)}</div>`:''}<div class="metrics">${metric(r.score,'Баллов','')}${metric(r.mistakes,'Ошибок','')}${metric(r.hints,'Подсказок','')}</div><p class="small-note">Максимум за этот квест — ${r.total*100} баллов.<br>Результат сохранён и доступен автору.</p><a class="btn btn-primary" href="#catalog">Найти новое приключение</a></section>`;
  const s=r.step;
  return `<a class="back" href="#runs">‹ Мои прохождения</a>${pageHead(r.title,'Не торопитесь. Иногда правильный вопрос важнее быстрого ответа.')}<div class="play-layout"><section class="panel play-question"><div class="eyebrow">Этап ${r.current+1} из ${r.total} · ${esc(r.category)}</div><h2>${esc(s.title)}</h2>${r.prologue?`<details class="case-file" ${r.current===0?'open':''}><summary>Завязка дела</summary><p>${esc(r.prologue)}</p></details>`:''}<div class="question-text">${esc(s.question)}</div><form id="answer-form" data-run="${r.id}" data-step="${s.id}"><label class="field">Ваш ответ<input name="answer" id="player-answer" autocomplete="off" placeholder="Запишите свою разгадку…" required maxlength="200"></label><p class="small-note">Регистр и лишние пробелы не важны. Ошибка: −10 баллов.</p><div class="play-buttons"><button type="submit" class="btn btn-primary">Проверить ответ</button>${s.has_hint?btn(s.hint_used?'Показать подсказку':'Взять подсказку · −20','hint',`data-run="${r.id}" data-step="${s.id}"`):''}${btn(s.hint_used?'ИИ-наводка':'ИИ-наводка · −20','ai-hint',`data-run="${r.id}" data-step="${s.id}"`,'btn-ai')}</div></form>${s.ai_hint?`<div class="hint-box ai-hint-box"><strong>Наводка GigaChat</strong><br>${esc(s.ai_hint)}</div>`:''}${s.hint_used?`<div class="hint-box"><strong>Подсказка</strong><br>${esc(s.hint)}</div>`:''}</section><aside><section class="panel outline"><h3>Ваш маршрут</h3><div class="outline-list">${r.outline.map((o,i)=>`<div class="outline-item ${o.done?'done':o.active?'active':''}"><span class="step-dot">${o.done?'✓':o.active?i+1:'·'}</span><span>${esc(o.title)}</span></div>`).join('')}</div>${progress(r.current,r.total)}<div class="score-strip"><span><strong>${r.score}</strong> баллов</span><span><strong>${r.mistakes}</strong> ошибок</span></div></section><section class="panel journal"><h3>Журнал улик</h3>${(r.journal||[]).length?r.journal.map((clue,i)=>`<details><summary>${i+1}. ${esc(clue.title)}</summary><p>${esc(clue.text)}</p></details>`).join(''):'<p>Здесь появятся сведения, которые вы раскроете по ходу дела.</p>'}</section><p class="small-note">Прогресс сохраняется после каждого действия. Можно вернуться позже с любого устройства.</p></aside></div>`;
}
function resultsView(q,rows){const done=rows.filter(r=>r.finished);return `<a class="back" href="#author">‹ Моя мастерская</a>${pageHead('Как проходит ваша история',q.title,btn('Обновить','refresh-results',`data-id="${q.id}"`)+`<a class="btn btn-primary" href="/api/author/quests/${q.id}/results.csv" download>Скачать CSV</a>`)}<div class="notice">Код приглашения: <strong class="code">${esc(q.code)}</strong> ${btn('Скопировать','copycode',`data-code="${esc(q.code)}"`,'btn-quiet')}<span>Данные обновляются по кнопке «Обновить».</span></div><div class="metrics">${metric(rows.length,'Участников','◎')}${metric(done.length,'Завершили квест','✳')}${metric(done.length?Math.round(done.reduce((s,r)=>s+r.score,0)/done.length):'—','Средний балл завершивших','◈')}</div><section class="panel"><h2>Участники и результаты</h2>${rows.length?`<div class="table-wrap"><table><thead><tr><th>Участник</th><th>Прогресс</th><th>Баллы</th><th>Ошибки</th><th>Подсказки</th><th>Статус</th></tr></thead><tbody>${rows.map(r=>`<tr><td>${esc(r.name)}</td><td>${r.current} / ${r.total}</td><td><strong>${r.score}</strong></td><td>${r.mistakes}</td><td>${r.hints}</td><td><span class="badge ${r.finished?'green':''}">${r.finished?'Завершён':'В процессе'}</span></td></tr>`).join('')}</tbody></table></div>`:'<p class="intro">Здесь появятся результаты, когда кто-нибудь начнёт ваш квест. Отправьте участникам код приглашения.</p>'}</section>`;}

function revelationView(result){const r=result.run;return `<a class="back" href="#runs">‹ Мои прохождения</a><section class="panel revelation"><div class="eyebrow">Улика раскрыта · ${esc(r.title)}</div><span class="revelation-mark">✦</span><h1>Теперь картина яснее.</h1><p>${esc(result.revelation)}</p><div class="revelation-foot"><span>${r.current} из ${r.total} этапов · ${r.score} баллов</span>${btn(r.finished?'Прочитать развязку':'Продолжить расследование','continue-story',`data-run="${r.id}"`,'btn-primary')}</div><p class="small-note">Эта улика сохранена в журнале. Перезагрузка не сотрёт прогресс.</p></section>`;}

function aiOutput(meta=null){
  if(!state.aiDraft)return '<p class="small-note">После генерации здесь появится история. Квест будет опубликован только по вашему решению.</p>';
  const q=state.aiDraft;
  return `<section class="ai-preview"><div class="eyebrow">Черновик для авторской проверки</div><h2>${esc(q.title)}</h2><p>${esc(q.description)}</p><ol>${q.steps.map(s=>`<li>${esc(s.title)}</li>`).join('')}</ol>${meta?`<p class="small-note">${esc(meta.model)} · ${meta.duration_ms} мс · вход ${meta.input_tokens??'не указан'} / выход ${meta.output_tokens??'не указан'} токенов</p>`:''}${btn('Открыть в редакторе','use-ai-draft','','btn-primary')}<p class="small-note">Проверьте, что у каждой загадки один ответ, все необходимые улики доступны и развязка объясняет историю. Для новой итерации укажите пожелания слева.</p></section>`;
}
function aiView(){
 const ready=state.aiStatus?.connected;
 return `${pageHead('ИИ-соавтор вашей истории','Дайте направление. GigaChat соберёт черновик, а последнее слово останется за вами.')}
 <div class="notice"><strong>${ready?'GigaChat подключён':'Подключите GigaChat'}</strong>${ready?' · '+esc(state.aiStatus.model):' — нужен ключ авторизации из личного кабинета API.'} Ключ хранится только в памяти этой сессии сервера и не попадает в проект или историю запросов.</div>
 <div class="ai-layout"><div><details class="panel ai-settings" ${ready?'':'open'}><summary>Настройки подключения</summary><form id="ai-connect-form"><label class="field">Ключ авторизации GigaChat<input type="password" name="authorization_key" id="gigachat-key" required minlength="16" maxlength="4096" autocomplete="off" placeholder="Введите ключ здесь, а не в чате"><small>Это Authorization Key (Basic), не Client ID. Передаётся серверу приложения для обращения к GigaChat.</small></label><label class="field">Тип доступа<select name="scope"><option value="GIGACHAT_API_PERS">Личный аккаунт — PERS</option><option value="GIGACHAT_API_B2B">Организация — B2B</option><option value="GIGACHAT_API_CORP">Организация — CORP</option></select></label><div class="play-buttons"><button type="submit" class="btn btn-primary">Проверить и подключить</button>${ready?btn('Отключить ключ','disconnect-ai','','btn-quiet'):''}</div></form></details>
 <form class="panel" id="ai-draft-form"><h2>${state.aiDraft?'Уточним историю':'Какое дело расследуем?'}</h2><label class="field">Тема и завязка<textarea name="theme" required minlength="10" maxlength="2000" placeholder="Например: закрытый отель, в котором каждую ночь меняются номера комнат…"></textarea></label><div class="field-row"><label class="field">Жанр<select name="genre">${CATEGORIES.map(c=>`<option ${c==='Детектив'?'selected':''}>${c}</option>`).join('')}</select></label><label class="field">Число этапов<input type="number" name="step_count" value="${state.aiDraft?.steps.length||4}" min="3" max="8" required></label></div><label class="field">Пожелания и уточнения<textarea name="instruction" maxlength="2000" placeholder="Сделай загадки связанными. Добавь ненадёжного свидетеля. Финал должен объяснять первую улику."></textarea></label><button class="btn btn-primary" type="submit">${state.aiDraft?'Отправить уточнение в GigaChat':'Создать историю с GigaChat'}</button><p class="small-note">Один запрос может занять несколько минут. Используется лимит вашего API-пакета; автоматических повторных генераций нет.</p></form><p id="ai-progress" class="form-status" role="status" aria-live="polite"></p></div>
 <aside class="panel" id="ai-output">${aiOutput()}</aside></div>
 <section class="panel ai-history"><h2>История ИИ-итераций</h2><p class="intro">Сохраняются запрос, ответ и фактические показатели использования. Секреты подключения сюда не записываются.</p>${state.aiHistory.length?state.aiHistory.map(g=>`<details><summary>${esc(g.kind==='hint'?'Наводка':g.kind==='refine'?'Уточнение':g.kind==='invalid'?'Некорректный ответ':'Создание')} · ${esc(g.model)} · ${new Date(g.created_at*1000).toLocaleString('ru-RU')}</summary><p class="small-note">Вход: ${g.input_tokens??'не указан'}; выход: ${g.output_tokens??'не указан'} токенов. ${g.duration_ms} мс.</p><h3>Запрос</h3><pre>${esc(g.prompt)}</pre><h3>Результат</h3><pre>${esc(JSON.stringify(g.result,null,2))}</pre></details>`).join(''):'<p class="small-note">Пока нет реальных обращений к модели в этом аккаунте.</p>'}</section>`;
}

async function navigate(){
  const version=++navigationId;const route=location.hash.slice(1)||'catalog';const [view,id]=route.split('/');
  document.querySelectorAll('[data-nav]').forEach(x=>x.classList.toggle('active',x.dataset.nav===(['edit','new','results'].includes(view)?'author':view==='play'?'runs':view)));
  $('#breadcrumb').innerHTML=`КвестЛаб <span>/</span> ${{catalog:'Исследовать',author:'Моя мастерская',runs:'Мои прохождения',new:'Новый квест',edit:'Редактор',play:'Прохождение',results:'Результаты',ai:'ИИ-соавтор','new-ai':'Черновик от ИИ'}[view]||'Исследовать'}`;
  if(view!=='catalog'&&!state.user){$('#main').innerHTML=empty('История начинается со знакомства','Войдите или создайте аккаунт, чтобы сохранять прогресс и создавать квесты.',btn('Войти в КвестЛаб','auth','','btn-primary'));return;}
  try{
    let html;
    if(view==='author')html=author();
    else if(view==='runs')html=runs();
    else if(view==='ai'){[state.aiStatus,state.aiHistory]=await Promise.all([api('/ai/status'),api('/ai/history')]);html=aiView();}
    else if(view==='new-ai'){state.editor={...newEditor(),...(state.aiDraft||{})};state.dirty=true;html=editorView();}
    else if(view==='new'){state.editor=newEditor();state.dirty=false;html=editorView();}
    else if(view==='edit'){state.editor=await api(`/author/quests/${Number(id)}`);state.dirty=false;html=editorView();}
    else if(view==='play')html=playView(await api(`/runs/${Number(id)}`));
    else if(view==='results'){const [q,rows]=await Promise.all([api(`/author/quests/${Number(id)}`),api(`/author/quests/${Number(id)}/results`)]);html=resultsView(q,rows);}
    else html=catalog();
    if(version===navigationId){$('#main').innerHTML=html;window.scrollTo({top:0});}
  }catch(e){if(version===navigationId)$('#main').innerHTML=empty('Не получилось открыть страницу',e.message,`<a class="btn" href="#catalog">Вернуться к квестам</a>`);}
}
function showDialog(html){modal.innerHTML=html;modal.showModal();}
function auth(mode='login'){
  state.authMode=mode;
  const html=`<button class="dialog-close" data-action="close-modal" aria-label="Закрыть">×</button><h2 id="modal-title">Рады знакомству.</h2><p>Ваши истории и открытия будут здесь.</p><div class="auth-tabs"><button data-action="auth-tab" data-mode="login" class="${mode==='login'?'active':''}">Войти</button><button data-action="auth-tab" data-mode="register" class="${mode==='register'?'active':''}">Создать аккаунт</button></div><form id="auth-form">${mode==='register'?'<label class="field">Как вас зовут<input name="name" required minlength="2" maxlength="80" autocomplete="name"></label>':''}<label class="field">Почта<input type="email" name="email" required maxlength="254" autocomplete="email"></label><label class="field">Пароль<input type="password" name="password" required minlength="10" maxlength="128" autocomplete="${mode==='register'?'new-password':'current-password'}"><small>От 10 символов.</small></label><p id="auth-error" class="form-status" role="alert"></p><button class="btn btn-primary wide" type="submit">${mode==='login'?'Войти в КвестЛаб':'Создать аккаунт'}</button></form>${state.demo?'<div class="demo-options"><p>Демонстрационные аккаунты для знакомства с продуктом</p><div>'+btn('Попробовать как игрок','demo',`data-role="player"`)+btn('Войти как автор','demo',`data-role="author"`)+'</div></div>':''}`;
  if(modal.open)modal.innerHTML=html;else showDialog(html);
}
function joinDialog(){if(!state.user){auth();return;}showDialog(`<button class="dialog-close" data-action="close-modal" aria-label="Закрыть">×</button><h2 id="modal-title">У вас есть код?</h2><p>Введите код от автора, чтобы открыть приключение.</p><form id="join-form"><label class="field">Код квеста<input name="code" class="join-input" placeholder="SIGNAL" minlength="4" maxlength="16" required autocomplete="off"></label><p class="form-status" id="join-error" role="alert"></p><button class="btn btn-primary wide">Открыть квест</button></form>`);}
async function start(code){if(!state.user){state.pendingCode=code;auth();return;}const r=await api('/runs/join',{method:'POST',body:{code}});if(modal.open)modal.close();await refresh();go('play/'+r.id);}
async function afterAuth(user){state.user=user;modal.close();await refresh();if(state.pendingCode){const code=state.pendingCode;state.pendingCode=null;await start(code);}else await navigate();toast('Добро пожаловать, '+user.name+'!');}
function confirmation(title,text,callback){showDialog(`<h2 id="modal-title">${esc(title)}</h2><p>${esc(text)}</p><div class="dialog-actions">${btn('Отмена','close-modal')}<button class="btn btn-primary" id="confirm-yes">Продолжить</button></div>`);$('#confirm-yes').addEventListener('click',async()=>{modal.close();try{await callback();}catch(e){toast(e.message);}},{once:true});}
async function copyCode(code){try{await navigator.clipboard.writeText(code);toast('Код скопирован: '+code);}catch{showDialog(`<h2 id="modal-title">Код приглашения</h2><p>Выделите и скопируйте код:</p><input class="code wide" readonly value="${esc(code)}" aria-label="Код приглашения"><div class="dialog-actions">${btn('Готово','close-modal')}</div>`);}}

document.addEventListener('input',event=>{
  if(event.target.id==='search'){state.search=event.target.value;$('#quest-grid').innerHTML=catalogCards();}
  if(event.target.closest('#editor-form'))state.dirty=true;
});
document.addEventListener('click',async event=>{
  const b=event.target.closest('[data-action]');if(!b)return;
  const action=b.dataset.action;
  try{
    if(action==='auth'){state.pendingCode=null;auth();}
    if(action==='auth-tab')auth(b.dataset.mode);
    if(action==='close-modal'){modal.close();state.pendingCode=null;}
    if(action==='join')joinDialog();
    if(action==='continue-story')go('play/'+Number(b.dataset.run));
    if(action==='use-ai-draft'&&state.aiDraft)go('new-ai');
    if(action==='disconnect-ai'){await api('/ai/connection',{method:'DELETE'});await navigate();toast('Ключ удалён из памяти текущей сессии');}
    if(action==='ai-hint'){b.disabled=true;const result=await api(`/runs/${Number(b.dataset.run)}/ai-hint`,{method:'POST',body:{step_id:Number(b.dataset.step)}});$('#main').innerHTML=playView(result.run);toast('Наводка GigaChat получена');}
    if(action==='start'){b.disabled=true;await start(b.dataset.code);b.disabled=false;}
    if(action==='demo'){b.disabled=true;await afterAuth(await api('/auth/login',{method:'POST',body:{email:b.dataset.role+'@questlab.local',password:'DemoQuest2026!'}}));}
    if(action==='logout'){await api('/auth/logout',{method:'POST'});state.user=null;state.mine=[];state.runs=[];await refresh();go('catalog');toast('Вы вышли из аккаунта');}
    if(action==='explore')$('#catalog-section').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
    if(action==='category'){state.category=b.dataset.category;document.querySelectorAll('[data-action="category"]').forEach(x=>{x.classList.toggle('active',x===b);x.setAttribute('aria-pressed',String(x===b));});$('#quest-grid').innerHTML=catalogCards();}
    if(action==='copycode')await copyCode(b.dataset.code);
    if(action==='add-step'||action==='remove-step'||action==='move-step'){
      readEditor();const q=state.editor;
      if(action==='add-step'){if(q.steps.length>=30)return toast('Максимум — 30 заданий');q.steps.push({title:'',question:'',answer:'',hint:'',reveal:''});}
      if(action==='remove-step')q.steps.splice(Number(b.dataset.index),1);
      if(action==='move-step'){const i=Number(b.dataset.index),j=i+Number(b.dataset.direction);[q.steps[i],q.steps[j]]=[q.steps[j],q.steps[i]];}
      state.dirty=true;$('#main').innerHTML=editorView();
      if(action==='add-step')document.querySelectorAll('.step-panel')[q.steps.length-1].scrollIntoView({block:'start'});
    }
    if(action==='publish'){
      if(!$('#editor-form').reportValidity())return;
      readEditor();confirmation('Опубликовать квест?','Он появится в общем каталоге. Содержание будет зафиксировано; для новой версии можно создать копию.',async()=>{const q=await saveEditor();await api(`/author/quests/${q.id}/publish`,{method:'POST'});await refresh();go('author');toast('Квест опубликован. Код: '+q.code);});
    }
    if(action==='delete')confirmation('Удалить черновик?','Удаление нельзя отменить.',async()=>{await api('/author/quests/'+Number(b.dataset.id),{method:'DELETE'});await refresh();await navigate();toast('Черновик удалён');});
    if(action==='duplicate'){const q=await api(`/author/quests/${Number(b.dataset.id)}/copy`,{method:'POST'});await refresh();go('edit/'+q.id);toast('Создана копия для редактирования');}
    if(action==='archive'){await api(`/author/quests/${Number(b.dataset.id)}/archive`,{method:'POST'});await refresh();await navigate();toast('Доступность квеста обновлена');}
    if(action==='hint'){
      b.disabled=true;const r=await api(`/runs/${Number(b.dataset.run)}/hint`,{method:'POST',body:{step_id:Number(b.dataset.step)}});$('#main').innerHTML=playView(r);toast('Подсказка открыта');
    }
    if(action==='refresh-results')await navigate();
  }catch(e){b.disabled=false;toast(e.message);}
});
document.addEventListener('submit',async event=>{
  const form=event.target;if(!['auth-form','join-form','editor-form','answer-form','ai-connect-form','ai-draft-form'].includes(form.id))return;
  event.preventDefault();const controls=[...form.querySelectorAll('button')];controls.forEach(b=>b.disabled=true);
  try{
    const data=Object.fromEntries(new FormData(form));
    if(form.id==='auth-form'){await afterAuth(await api('/auth/'+state.authMode,{method:'POST',body:data}));}
    if(form.id==='join-form')await start(data.code);
    if(form.id==='editor-form'){const q=await saveEditor();state.dirty=false;go('edit/'+q.id);toast('Черновик сохранён');}
    if(form.id==='ai-connect-form'){try{state.aiStatus=await api('/ai/connection',{method:'POST',body:data});await navigate();toast('GigaChat подключён. Модель: '+state.aiStatus.model);}finally{form.reset();}}
    if(form.id==='ai-draft-form'){const status=$('#ai-progress');if(status)status.textContent='Ожидаем ответ GigaChat, до 3 минут. Не закрывайте страницу и не запускайте повторный запрос…';const result=await api('/ai/draft',{method:'POST',body:{theme:data.theme,genre:data.genre,step_count:Number(data.step_count),instruction:data.instruction,draft:state.aiDraft}});state.aiDraft=result.draft;state.aiHistory=await api('/ai/history');const box=$('#ai-output');if(box)box.innerHTML=aiOutput(result.generation);if(status)status.textContent='Черновик создан. Можно задать уточнение или открыть редактор.';toast('Ответ GigaChat получен');}
    if(form.id==='answer-form'){
      const result=await api(`/runs/${Number(form.dataset.run)}/answer`,{method:'POST',body:{step_id:Number(form.dataset.step),answer:data.answer}});
      $('#main').innerHTML=result.correct&&result.revelation?revelationView(result):playView(result.run);await refresh();
      toast(result.correct?(result.run.finished?'Квест пройден! Все ключи найдены.':'Верно! Следующий этап открыт.'):'Пока не совпало. Попробуйте ещё раз. −10 баллов.');
      $('#player-answer')?.focus();
    }
  }catch(e){const target=form.id==='auth-form'?$('#auth-error'):form.id==='join-form'?$('#join-error'):form.id.startsWith('ai-')?$('#ai-progress'):null;if(target)target.textContent=e.message;else toast(e.message);}
  finally{controls.forEach(b=>b.disabled=false);}
});
window.addEventListener('beforeunload',event=>{if(state.dirty){event.preventDefault();event.returnValue='';}});
document.addEventListener('click',event=>{const link=event.target.closest('a[href^="#"]');if(link?.classList.contains('skip')){event.preventDefault();$('#main').focus();$('#main').scrollIntoView();return;}if(link&&state.dirty&&link.getAttribute('href')!=='#'+location.hash.slice(1)){event.preventDefault();const target=link.getAttribute('href').slice(1);confirmation('Уйти без сохранения?','Несохранённые изменения будут потеряны.',()=>{state.dirty=false;go(target);});}});
window.addEventListener('hashchange',()=>{state.dirty=false;navigate();});
modal.addEventListener('click',e=>{if(e.target===modal){const r=modal.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom){modal.close();state.pendingCode=null;}}});
modal.addEventListener('cancel',()=>{state.pendingCode=null;});
(async()=>{try{state.demo=(await api('/config')).demo;try{state.user=await api('/auth/me');}catch(e){if(e.status!==401)throw e;}await refresh();await navigate();}catch(e){$('#main').innerHTML=empty('Мастерская пока недоступна',e.message,btn('Повторить','reload'));}})();
document.addEventListener('click',e=>{if(e.target.closest('[data-action="reload"]'))location.reload();});
