"""Main academic report from the verified detailed report data."""
from pathlib import Path
import json,re
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
ROOT=Path(__file__).resolve().parents[1];DOCS=ROOT/'docs';OUT=ROOT/'report'
blocks=json.loads((DOCS/'report_data.json').read_text(encoding='utf-8'))
profile=json.loads((DOCS/'submission-profile.json').read_text(encoding='utf-8')) if (DOCS/'submission-profile.json').exists() else {'name':'Самойлова Юлия','university':'','group':'','list_number':''}
d=Document();s=d.sections[0]
s.page_width=Cm(21);s.page_height=Cm(29.7);s.left_margin=Cm(3);s.right_margin=Cm(1.5);s.top_margin=s.bottom_margin=Cm(2)
s.header_distance=s.footer_distance=Cm(1);s.different_first_page_header_footer=True
for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption','Footer']:
 st=d.styles[name];st.font.name='Times New Roman';st.font.color.rgb=RGBColor(0,0,0)
 fonts=st._element.get_or_add_rPr().get_or_add_rFonts()
 for a in ['ascii','hAnsi','eastAsia','cs']:fonts.set(qn('w:'+a),'Times New Roman')
 for a in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:fonts.attrib.pop(qn('w:'+a),None)
st=d.styles['Normal'];st.font.size=Pt(14);st.paragraph_format.line_spacing=1.2;st.paragraph_format.space_after=Pt(5);st.paragraph_format.first_line_indent=Cm(1.25)
for name,size in [('Heading 1',14),('Heading 2',12),('Heading 3',12)]:
 st=d.styles[name];st.font.size=Pt(size);st.font.bold=True;st.paragraph_format.keep_with_next=True
 st.paragraph_format.first_line_indent=Cm(0);st.paragraph_format.space_before=Pt(10);st.paragraph_format.space_after=Pt(6)
d.styles['Caption'].font.size=Pt(12);d.styles['Caption'].paragraph_format.first_line_indent=Cm(0);d.styles['Caption'].paragraph_format.line_spacing=1
footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
def p(txt,small=False):
 para=d.add_paragraph(txt)
 if small:
  para.paragraph_format.first_line_indent=Cm(0);para.paragraph_format.line_spacing=1.05
  for r in para.runs:r.font.size=Pt(12)
 return para
def h(txt):return d.add_paragraph(txt,style='Heading 1')
def link(para,label,url):
 el=OxmlElement('w:hyperlink');el.set(qn('r:id'),para.part.relate_to(url,RT.HYPERLINK,is_external=True))
 r=OxmlElement('w:r');rp=OxmlElement('w:rPr');u=OxmlElement('w:u');u.set(qn('w:val'),'single');rp.append(u);r.append(rp)
 t=OxmlElement('w:t');t.text=label;r.append(t);el.append(r);para._p.append(el)
def table(headers,rows,widths=None):
 t=d.add_table(rows=1,cols=len(headers));t.autofit=False;widths=widths or [16.4/len(headers)]*len(headers)
 for i,w in enumerate(widths):t.columns[i].width=Cm(w)
 for i,x in enumerate(headers):t.rows[0].cells[i].text=x
 for values in rows:
  for cell,value in zip(t.add_row().cells,values):cell.text=str(value)
 borders=OxmlElement('w:tblBorders')
 for edge in ['top','left','bottom','right','insideH','insideV']:
  e=OxmlElement('w:'+edge);e.set(qn('w:val'),'single');e.set(qn('w:sz'),'4');e.set(qn('w:color'),'999999');borders.append(e)
 t._tbl.tblPr.append(borders)
 for ri,row in enumerate(t.rows):
  tr=row._tr.get_or_add_trPr();tr.append(OxmlElement('w:cantSplit'))
  if ri==0:tr.append(OxmlElement('w:tblHeader'))
  for ci,cell in enumerate(row.cells):
   cell.width=Cm(widths[ci])
   for para in cell.paragraphs:
    para.paragraph_format.first_line_indent=Cm(0);para.paragraph_format.line_spacing=1;para.paragraph_format.space_after=Pt(4);para.paragraph_format.keep_with_next=ri==0
    for run in para.runs:run.font.size=Pt(11.5);run.bold=ri==0
 p('').paragraph_format.space_after=Pt(0)
def pic(name,caption):
 para=d.add_paragraph();para.paragraph_format.first_line_indent=Cm(0);para.paragraph_format.keep_with_next=True
 para.add_run().add_picture(str(DOCS/'screenshots'/name),width=Cm(16))
 d.add_paragraph(caption,style='Caption')
def center(txt,bold=False):
 para=p(txt);para.alignment=WD_ALIGN_PARAGRAPH.CENTER;para.paragraph_format.first_line_indent=Cm(0)
 for r in para.runs:r.bold=bold
 return para
center('МИНОБРНАУКИ РОССИИ')
if profile.get('university'):
 center('Федеральное государственное бюджетное образовательное учреждение высшего образования')
 center(profile['university'],True)
else:center('Учебная практическая работа')
p('');p('');center('ОТЧЁТ',True)
center('по дисциплине «Промпт-инжиниринг»');center('Практическая работа № 3')
center('на тему: «Разработка сервиса „КвестЛаб“ для создания и прохождения сюжетных квестов с использованием GigaChat»')
p('');p('Выполнила: '+profile['name']).alignment=WD_ALIGN_PARAGRAPH.RIGHT
if profile.get('group'):p('Группа: '+profile['group']).alignment=WD_ALIGN_PARAGRAPH.RIGHT
if profile.get('list_number'):p('Номер в списке: '+str(profile['list_number'])).alignment=WD_ALIGN_PARAGRAPH.RIGHT
center('Москва 2026').paragraph_format.space_before=Pt(110)
d.add_page_break();h('СОДЕРЖАНИЕ').alignment=WD_ALIGN_PARAGRAPH.CENTER
# Verified page references from the previous render, one-page contents.
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
if (DOCS/'toc-pages.json').exists():
 for title,page in json.loads((DOCS/'toc-pages.json').read_text(encoding='utf-8')).items():
  para=p(title+'\t'+str(page))
  para.paragraph_format.first_line_indent=Cm(0)
  para.paragraph_format.tab_stops.add_tab_stop(Cm(16.2),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS)
else:
 p('Содержание уточняется после вёрстки.')
d.add_page_break();h('ВВЕДЕНИЕ')
para=p('Репозиторий проекта: ',True);link(para,'https://github.com/uliannnna/questlab','https://github.com/uliannnna/questlab')
para=p('Приложение (промпты и развёрнутые результаты): ',True);link(para,'QuestLab_appendix.pdf','https://github.com/uliannnna/questlab/blob/main/report/QuestLab_appendix.pdf')
para=p('Успешная непрерывная интеграция: ',True);link(para,'GitHub Actions, запуск 48567296301','https://github.com/uliannnna/questlab/actions/runs/48567296301')
p('Цель работы — разработать программный продукт по этапам с помощью ИИ: от идеи и требований до кода, тестирования и подготовки серверной поставки. «КвестЛаб» помогает автору создать связанное расследование, проверить задания и опубликовать его, а игроку — пройти историю с сохранением прогресса.')
p('В продукт встроен GigaChat: генерация и уточнение черновика и наводки по текущему заданию. Правильность ответа, права и публикацию контролирует сервер. Использованы Python, FastAPI, SQLAlchemy, HTML/CSS/JavaScript, SQLite локально, PostgreSQL и Docker в серверной конфигурации.')
p('Здесь приведены промпты и краткие результаты; отдельное приложение QuestLab_appendix.pdf раскрывает этапы подробнее. Рабочие формулировки промптов приведены для воспроизведения процесса; фактические уточнения из переписки отмечены отдельно. Это не дословная стенограмма. Модели и инструменты, которыми в проекте не пользовались, не приписываются.')
p('Подтверждён локальный MVP: приложение запущено в Docker с PostgreSQL, все 41 тестов пройдены на каждой из двух БД, удалённый GitHub CI успешен. Исторический браузерный сценарий приведён отдельно от новой API-проверки. Адаптер GigaChat проверен HTTP-имитацией; живая генерация пока не подтверждена. Публичный сервер организации и HTTPS в этой работе не развёрнуты.')
# Main report: all prompts, concise observed results, selected tables, figures.
active=0;i=0;fig=0
selected_tables={'Решение','Код','Таблица','Роль','Проверка','Критерий'}
while i<len(blocks):
 b=blocks[i];kind=b[0]
 if kind=='h':
  m=re.match(r'^(\d+)\. (.*)',b[1])
  if m:active=int(m[1]);h(m[1]+' '+m[2])
  else:active=0
 elif active and kind=='prompt':
  para=p(f'Промпт {int(b[1][1:])}. {b[2]}',True)
  for run in para.runs:run.bold=True
  para.paragraph_format.keep_with_next=True
  para=p(b[3],True);para.paragraph_format.left_indent=Cm(.25);para.paragraph_format.keep_together=True;para.paragraph_format.keep_with_next=True
  results=[];j=i+1
  while j<len(blocks) and blocks[j][0] not in ('prompt','h','table','image'):
   if blocks[j][0]=='p':results.append(blocks[j][1])
   j+=1
  # Two sentences from each first result paragraph; meaning and limitations remain in appendix.
  summary=[]
  for txt in results[:2]:summary.extend(re.split(r'(?<=[.!?])\s+(?=[А-ЯA-Z«])',txt)[:2])
  if b[1]=='P21':
   summary=['Код опубликован в private-репозитории https://github.com/uliannnna/questlab. GitHub Actions успешно выполнил 41 тестов на каждой БД, проверку JavaScript, сборку Docker и container smoke; запуск 48567296301. Автоматический CD не настроен.']
  if b[1]=='P15':
   summary.append('После живой ошибки JSON добавлены response_format json_schema и извлечение одного Markdown JSON-блока; невалидный ответ и usage сохраняются отдельно. OAuth/models успешны; повторная генерация после исправления ещё не подтверждена.')
  if b[1]=='P12':
   summary=['Функция готова, когда действие доступно в интерфейсе, сервер проверяет ввод и права, данные сохраняются, а существенное правило подтверждено тестом. Локальные UI, API и SQLite проверены; выполнено 41 тестов и полное новое прохождение в браузере. Контейнерный запуск с PostgreSQL и удалённый CI подтверждены. Для полной внешней приёмки нужны живой ответ GigaChat и публичный сервер с HTTPS. Критерии готовности разделяют проверенную функцию, подготовленную конфигурацию и подтверждённое развёртывание.']
  p('Результат: '+' '.join(summary),True).paragraph_format.space_after=Pt(10)
 elif active and kind=='table' and b[1][0] in selected_tables:
  widths=[w*2.54 for w in b[3]] if b[3] else None
  table(b[1],b[2],widths)
 # Add figures at the end of chosen numbered sections.
 next_is_section=i+1<len(blocks) and blocks[i+1][0]=='h'
 if active and next_is_section:
  if active==2:fig+=1;pic('catalog.jpg',f'Рисунок {fig}. Каталог трёх сюжетных расследований.')
  if active==3:
   for name,caption in [('architecture.png','Границы компонентов и внешняя LLM.'),('database.png','Связи семи таблиц. Ключ GigaChat в реляционную БД не записывается.')]:fig+=1;pic(name,f'Рисунок {fig}. '+caption)
  if active==5:
   for name,caption in [('play.jpg','Текущая задача и журнал найденных улик.'),('finish.jpg','Завершение истории и сохранённый результат 570/600.'),('ai.jpg','Форма подключения GigaChat и создания LLM-черновика.')]:fig+=1;pic(name,f'Рисунок {fig}. '+caption)
  if active==6:
   p('Листинг 1. Фактический результат pytest',True)
   para=p('PostgreSQL: 41 passed, 1 warning in 18.37s\nSQLite (Windows): 41 passed, 1 warning in 16.46s',True)
   for run in para.runs:run.font.name='Consolas';run.font.size=Pt(11)
   p('Свидетельства: docs/evidence/pytest-windows-postgresql-final.xml, pytest-windows-sqlite-final.xml и docs/verification.md. В Chromium пройден NIGHT731: 570/600 после одной ошибки и одной подсказки. ИИ-форма проверена при ширине iframe 390 px: scrollWidth = clientWidth = 375 px. Приёмка, нагрузка и исследование удобства не проводились.',True)
  if active==7:
   p('Фактически выполнены docker compose config, build, up и restart app. app/db healthy; HTTP API подтвердил создание, публикацию, сохранение первого этапа после restart и результат 300/300. Журналы находятся в docs/evidence/. Отдельный UI-прогон Windows не завершён из-за ошибки инструмента управления браузером. CD, публикация образа и удалённые релизы не настроены.',True)
  if active==8:p('Токены берутся из usage реального ответа. При известном тарифе C = Tin×Pin/1000 + Tout×Pout/1000. Отсутствующий usage хранится как null. Фиктивные 200/100 в тестах не относятся к аккаунту пользователя. TLS проверяется; введённые в UI ключи находятся в памяти одной сессии.',True)
 i+=1
h('ЗАКЛЮЧЕНИЕ')
p('Создан локально работающий full-stack продукт: авторские квесты, публикация и копирование, серверная игра, сохранение прогресса, журнал улик, развязка, статистика и CSV. После обратной связи контент переработан в три расследования по шесть этапов. В продукт встроен GigaChat для генерации, уточнения и наводок.')
p('Подтверждены 41 тестов на SQLite и 40 на PostgreSQL, локальный Docker-запуск с сохранением прогресса после restart app и успешный GitHub CI. Исторический браузерный сценарий дал 570/600, новый API-сценарий в Docker — 300/300. Требуют завершения живая проверка GigaChat, повторная UI-приёмка Windows и серверный HTTPS-smoke.')
p('Практический вывод по промпт-инжинирингу: роль, конкретные файлы, ограничения, формат и способ проверки делают запрос управляемым. Уточнения сюжетной связности изменили модель данных и интерфейс. Структурный ответ ИИ необходимо проверять кодом, а смысловую правильность — независимым решением задачи.')
h('СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ')
for b in blocks:
 if b[0]=='source':
  para=p(b[1]+'. ',True);link(para,b[2],b[3]);para.add_run(' (дата обращения: '+('10.12.2026' if b[1]=='9' else '09.12.2026')+').')
p('Требования задания: предоставленная расшифровка занятия и два скриншота. Образец оформления: предоставленный отчёт М. В. Чибисова «Ширма», 24 страницы. Его показатели тестов, модели и релизы не относятся к «КвестЛаб».',True)
d.core_properties.title='КвестЛаб. Практическая работа № 3';d.core_properties.author=profile['name']
d.save(OUT/'QuestLab_report.docx')
print('Created main report. Profile:',profile)
