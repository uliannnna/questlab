from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
out=Path(__file__).resolve().parents[1]/'docs'/'screenshots'
def box(ax,x,y,w,h,txt):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.02',facecolor='#f4f1fb',edgecolor='#5d4c83',linewidth=1.2))
 ax.text(x+w/2,y+h/2,txt,ha='center',va='center',fontsize=12,linespacing=1.5)
def arrow(ax,a,b,label='',rad=0):
 ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=12,color='#545466',connectionstyle=f'arc3,rad={rad}'))
 if label:ax.text((a[0]+b[0])/2+.05,(a[1]+b[1])/2,label,fontsize=9,color='#555555',ha='left')
f,ax=plt.subplots(figsize=(10,5.3));ax.set(xlim=(0,10),ylim=(0,5.3));ax.axis('off')
box(ax,3.2,4.3,3.6,.7,'Браузер\nHTML / CSS / JavaScript')
box(ax,3.2,3,3.6,.7,'Caddy: HTTPS\nСерверный профиль')
box(ax,3.2,1.65,3.6,.7,'FastAPI\nПрава, игра, валидация')
box(ax,.1,.1,3.1,.8,'Реляционная БД\nPostgreSQL / SQLite')
box(ax,3.65,.1,2.7,.8,'RAM сессии\nКлюч и лимиты')
box(ax,7,.1,2.9,.8,'GigaChatClient\nOAuth / TLS → API')
arrow(ax,(5,4.3),(5,3.7),'HTTPS');arrow(ax,(5,3),(5,2.35),'JSON')
arrow(ax,(4,1.65),(1.6,.9));arrow(ax,(5,1.65),(5,.9));arrow(ax,(6,1.65),(8.4,.9),'Текст / JSON')
f.tight_layout();f.savefig(out/'architecture.png',dpi=180,bbox_inches='tight');plt.close(f)
f,ax=plt.subplots(figsize=(10,6));ax.set(xlim=(0,10),ylim=(0,6));ax.axis('off')
boxes={'users':(3.6,4.8,2.8,.85,'users\nПользователь'), 'sessions':(.2,3.05,2.5,.85,'sessions\nСессии'),
'quests':(3.6,3.05,2.8,.85,'quests\nКвесты'), 'ai_generations':(7.25,3.05,2.6,.85,'ai_generations\nИИ-запросы'),
'steps':(.3,1.35,2.5,.85,'steps\nЭтапы'), 'runs':(6.7,1.35,2.8,.85,'runs\nПрохождения'),
'attempts':(3.6,.05,2.8,.85,'attempts\nПопытки')}
for x,y,w,h,t in boxes.values():box(ax,x,y,w,h,t)
arrow(ax,(4,4.8),(1.45,3.9),'1:N');arrow(ax,(5,4.8),(5,3.9),'1:N');arrow(ax,(6,4.8),(8.5,3.9),'1:N')
ax.plot([6.4,9.98,9.98],[5.15,5.15,1.78],color='#545466',linewidth=1)
arrow(ax,(9.98,1.78),(9.5,1.78));ax.text(9.55,4.25,'1:N',fontsize=9,color='#555555')
arrow(ax,(4.1,3.05),(1.6,2.2),'1:N');arrow(ax,(5.9,3.05),(8.1,2.2),'1:N')
arrow(ax,(1.6,1.35),(4.1,.9),'1:N');arrow(ax,(8.1,1.35),(5.9,.9),'1:N')
f.tight_layout();f.savefig(out/'database.png',dpi=180,bbox_inches='tight');plt.close(f)
