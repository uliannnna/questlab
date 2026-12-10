"""Build the Russian project report and prompt catalogue (optional doc dependencies).
Run from the project root: python scripts/build_report.py
Requires python-docx, matplotlib, Pillow; not required by the application.
"""
from pathlib import Path
import json
import re

ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/'docs'
OUT=ROOT/'report'
OUT.mkdir(exist_ok=True)
PROMPTS={}
BLOCKS=[]

def h(text): BLOCKS.append(('h',text))
def sub(text): BLOCKS.append(('sub',text))
def p(text,refs=()): BLOCKS.append(('p',text,refs))
def table(headers,rows,widths=None): BLOCKS.append(('table',headers,rows,widths))
def image(name,caption,width=6.3): BLOCKS.append(('image',name,caption,width))
def prompt(code,title,text,artifacts):
    PROMPTS[code]={'id':code,'title':title,'provenance':'Воспроизводимая рабочая формулировка по этапу; не дословная стенограмма.',
                   'prompt':text,'result_artifacts':artifacts}
    BLOCKS.append(('prompt',code,title,text,artifacts))

SOURCES={
 '1':('Actionbound. Quiz','https://en.actionbound.com/help/article/quiz-element'),
 '2':('Genially. Create an online escape room','https://genially.com/create/escape-room/'),
 '3':('FastAPI. Testing','https://fastapi.tiangolo.com/tutorial/testing/'),
 '4':('Docker. Control startup and shutdown order in Compose','https://docs.docker.com/compose/how-tos/startup-order/'),
 '5':('PostgreSQL 17. SQL Dump','https://www.postgresql.org/docs/17/backup-dump.html'),
 '6':('GigaChat. Авторизация и URL','https://developers.sber.ru/docs/ru/gigachat/api/reference/rest/gigachat-api'),
 '7':('GigaChat. Сертификаты','https://developers.sber.ru/docs/ru/gigachat/certificates'),
 '8':('GigaChat. Генерация ответа','https://developers.sber.ru/docs/ru/gigachat/api/reference/rest/post-chat'),
}

from report_content import build
build(globals())


def export_text():
    (DOCS/'prompts.json').write_text(json.dumps(list(PROMPTS.values()),ensure_ascii=False,indent=2),encoding='utf-8')
    md=['# КвестЛаб. Отчёт по разработке программного продукта','',
        '9 декабря 2026 года. Учебный проект по промпт-инжинирингу.','',
        'В отчёте приведены рабочие формулировки промптов для воспроизведения этапов и фактические уточнения из переписки; это не дословная стенограмма. Результаты и проверки относятся к созданной версии 1.1; планы и внешние проверки отмечены отдельно.','']
    for b in BLOCKS:
        kind=b[0]
        if kind=='h':md+=['## '+b[1],'']
        if kind=='sub':md+=['### '+b[1],'']
        if kind=='p':md+=[b[1]+' '+''.join(f'[{k}]({SOURCES[k][1]}) ' for k in b[2]),'']
        if kind=='prompt':md+=['### '+b[1]+'. '+b[2],'', '> '+b[3], '', '**Связанные результаты:** '+', '.join(b[4]),'']
        if kind=='table':
            md+=['| '+' | '.join(b[1])+' |','| '+' | '.join('---' for _ in b[1])+' |']
            md+=['| '+' | '.join(row)+' |' for row in b[2]]+['']
        if kind=='image':md+=['!['+b[2]+'](screenshots/'+b[1]+')','']
        if kind=='source':md+=[f'[{b[1]}] [{b[2]}]({b[3]})','']
    (DOCS/'report.md').write_text('\n'.join(md),encoding='utf-8')
    (DOCS/'report_data.json').write_text(json.dumps(BLOCKS,ensure_ascii=False,indent=2),encoding='utf-8')
    # Focused documents are extracted from exactly the same report content.
    text='\n'.join(md)
    (DOCS/'requirements.md').write_text('# Требования КвестЛаб\n\n'+text.split('## 2. Требования и проектирование продукта')[1].split('## 3.')[0],encoding='utf-8')
    (DOCS/'api.md').write_text('# Архитектура и API КвестЛаб\n\n'+text.split('## 3. Архитектура и техническое проектирование')[1].split('## 4.')[0]+'\nПолная схема: [openapi.json](openapi.json).\n',encoding='utf-8')
    (DOCS/'defense.md').write_text('# Защита КвестЛаб\n\n'+text.split('## Приложение Б. Короткая защита и вопросы')[1].split('## Источники')[0],encoding='utf-8')


def export_docx():
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    d=Document()
    s=d.sections[0];s.page_width=Inches(8.5);s.page_height=Inches(11)
    s.top_margin=s.bottom_margin=s.left_margin=s.right_margin=Inches(1)
    s.header_distance=s.footer_distance=Inches(.45)
    for name in ['Normal','Title','Subtitle','Heading 1','Heading 2','Heading 3','Caption','Header','Footer','List Bullet']:
        style=d.styles[name];style.font.name='Times New Roman';style.font.color.rgb=RGBColor(0,0,0)
        style._element.get_or_add_rPr().get_or_add_rFonts().set(qn('w:eastAsia'),'Times New Roman')
        for attr in ['asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme']:
            style._element.get_or_add_rPr().get_or_add_rFonts().attrib.pop(qn('w:'+attr),None)
    normal=d.styles['Normal'];normal.font.size=Pt(12)
    normal.paragraph_format.line_spacing=1.1;normal.paragraph_format.space_after=Pt(6)
    normal.paragraph_format.widow_control=True
    for name,size in [('Title',19),('Heading 1',15),('Heading 2',12.5),('Heading 3',12)]:
        style=d.styles[name];style.font.size=Pt(size);style.font.bold=True
        style.paragraph_format.keep_with_next=True;style.paragraph_format.space_before=Pt(12)
        style.paragraph_format.space_after=Pt(6)
    d.styles['Heading 1'].paragraph_format.page_break_before=False
    d.styles['Subtitle'].font.size=Pt(12)
    d.styles['Caption'].font.size=Pt(10.5);d.styles['Caption'].font.italic=True
    d.styles['Caption'].paragraph_format.keep_with_next=False
    for border in d.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):border.set(qn('w:val'),'nil')
    d.core_properties.title='КвестЛаб. Разработка программного продукта с помощью ИИ'
    d.core_properties.subject='Учебный отчёт по промпт-инжинирингу'
    d.core_properties.author='Юлия Самойлова'
    header=s.header.paragraphs[0];header.text='КвестЛаб. Разработка программного продукта';header.style='Header'
    for r in header.runs:r.font.size=Pt(10)
    footer=s.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
    field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)

    def link(paragraph,label,url):
        el=OxmlElement('w:hyperlink');el.set(qn('r:id'),paragraph.part.relate_to(url,RT.HYPERLINK,is_external=True))
        r=OxmlElement('w:r');rp=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts')
        for a in ['ascii','hAnsi','eastAsia']:fonts.set(qn('w:'+a),'Times New Roman')
        rp.append(fonts);color=OxmlElement('w:color');color.set(qn('w:val'),'333366');rp.append(color)
        r.append(rp);t=OxmlElement('w:t');t.text=label;r.append(t);el.append(r);paragraph._p.append(el)

    def add_table(headers,rows,widths):
        tab=d.add_table(rows=1,cols=len(headers));tab.alignment=WD_TABLE_ALIGNMENT.CENTER;tab.autofit=False
        if widths is None:widths=[6.4/len(headers)]*len(headers)
        for i,w in enumerate(widths):tab.columns[i].width=Inches(w)
        pr=tab._tbl.tblPr;borders=OxmlElement('w:tblBorders')
        for edge in ['top','left','bottom','right','insideH','insideV']:
            el=OxmlElement('w:'+edge);el.set(qn('w:val'),'single');el.set(qn('w:sz'),'4');el.set(qn('w:color'),'D9D9D9');borders.append(el)
        pr.append(borders)
        for i,value in enumerate(headers):tab.rows[0].cells[i].text=value
        for values in rows:
            cells=tab.add_row().cells
            for i,value in enumerate(values):cells[i].text=str(value)
        for ri,row in enumerate(tab.rows):
            trpr=row._tr.get_or_add_trPr()
            if ri==0:
                repeat=OxmlElement('w:tblHeader');repeat.set(qn('w:val'),'true');trpr.append(repeat)
            no_split=OxmlElement('w:cantSplit');trpr.append(no_split)
            for ci,cell in enumerate(row.cells):
                cell.width=Inches(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
                tcpr=cell._tc.get_or_add_tcPr()
                margins=OxmlElement('w:tcMar')
                for edge in ['top','bottom','left','right']:
                    e=OxmlElement('w:'+edge);e.set(qn('w:w'),'85');e.set(qn('w:type'),'dxa');margins.append(e)
                tcpr.append(margins)
                if ri==0:
                    shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EFEFEF');tcpr.append(shade)
                for paragraph in cell.paragraphs:
                    paragraph.paragraph_format.space_after=Pt(3);paragraph.paragraph_format.line_spacing=1.05
                    paragraph.paragraph_format.keep_with_next=ri==0
                    for run in paragraph.runs:run.font.size=Pt(10.5);run.bold=ri==0
        d.add_paragraph().paragraph_format.space_after=Pt(0)

    d.add_paragraph('КвестЛаб. Приложение',style='Title')
    d.add_paragraph('Промпты и развёрнутые результаты этапов',style='Subtitle')
    d.add_paragraph('Учебный отчёт по промпт-инжинирингу\nПодготовлено для Юлии Самойловой\n9 декабря 2026 года')
    d.add_paragraph('Создан конструктор сюжетных квестов с GigaChat: автор получает и уточняет черновик, проверяет задания и публикует; игрок проходит историю, собирает улики и читает развязку. Сервер проверяет ответы и сохраняет прогресс. Версия 1.1.')
    add_table(['Результат','Состояние'],[
      ['Интерфейс, API и SQLite','Реализованы, запущены и проверены.'],
      ['Автоматические проверки','39 тестов прошли; новый сюжет пройден в браузере.'],
      ['GigaChat','Интеграция реализована и mock-проверена; live-ответ ожидает ключ.'],
      ['PostgreSQL','Подготовлен серверный профиль; полный API-прогон не выполнен.'],
      ['Docker, HTTPS и CI','Файлы подготовлены. Целевой запуск и удалённый workflow не выполнены.'],
      ['Промпты и результаты','30 рабочих промптов, результаты, уточнения и связанные проверки.']],[2.0,4.4])
    d.add_paragraph('Методика отчёта',style='Heading 2')
    d.add_paragraph('В отчёте приведены рабочие формулировки промптов для воспроизведения этапов и фактические уточнения из переписки; это не дословная стенограмма. Результаты описывают созданную версию и наблюдаемые проверки. Плановые часы, внешние проверки и неподтверждённые гипотезы выделены отдельно.')
    d.add_paragraph('Структура следует этапам жизненного цикла программного продукта и требованиям из предоставленной расшифровки: идея, требования, архитектура, планирование, разработка, тестирование, развёртывание, эксплуатация, документация и развитие.')
    d.add_paragraph('Как читать отчёт',style='Heading 2')
    d.add_paragraph('В каждом этапе сначала приведён промпт, затем результат и принятое решение. Исходный код и полные технические свидетельства находятся в приложенном архиве. Приложения отчёта содержат интерфейс и сценарий защиты.')

    for b in BLOCKS:
        kind=b[0]
        if kind=='h':
            para=d.add_paragraph(b[1],style='Heading 1')
            if b[1].startswith(('1. ', 'Приложение А.')):para.paragraph_format.page_break_before=True
        elif kind=='sub':d.add_paragraph(b[1],style='Heading 2')
        elif kind=='p':
            para=d.add_paragraph(b[1])
            for key in b[2]:para.add_run(' ');link(para,'['+key+']',SOURCES[key][1])
        elif kind=='prompt':
            d.add_paragraph('Промпт '+b[1]+'. '+b[2],style='Heading 2')
            para=d.add_paragraph(b[3]);para.paragraph_format.left_indent=Inches(.12)
            para.paragraph_format.space_after=Pt(8);para.paragraph_format.keep_together=True;para.paragraph_format.keep_with_next=True
            pp=d.add_paragraph('Связанные результаты: '+', '.join(b[4]));pp.paragraph_format.keep_with_next=True
            for run in pp.runs:run.font.size=Pt(10.5);run.italic=True
        elif kind=='table':add_table(b[1],b[2],b[3])
        elif kind=='image':
            # Keep each image and caption together; no floating overlays.
            para=d.add_paragraph();para.paragraph_format.keep_with_next=True
            para.add_run().add_picture(str(DOCS/'screenshots'/b[1]),width=Inches(b[3]))
            d.add_paragraph(b[2],style='Caption')
        elif kind=='source':
            para=d.add_paragraph('['+b[1]+'] ');para.paragraph_format.keep_with_next=True;link(para,b[2],b[3])
    d.save(OUT/'QuestLab_appendix.docx')


if __name__=='__main__':
    export_text()
    export_docx()
    print('Created report/QuestLab_appendix.docx, docs/report.md and 30 prompts.')
