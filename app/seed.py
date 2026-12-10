"""Opt-in demonstration data; never enabled implicitly in production."""
from sqlalchemy import select
from .database import User, Quest, Step
from .security import hash_password, normalize_answer

DEMO_PASSWORD = 'DemoQuest2026!'
from .stories import STORIES

LEGACY_TITLES = {
    'SIGNAL': 'Сигнал из обсерватории',
    'PROTOCOL': 'Протокол 404',
    'SOURCE': 'По следам источника',
}



def seed(factory):
    with factory() as db:
        author = db.scalar(select(User).where(User.email == 'author@questlab.local'))
        if not author:
            author = User(email='author@questlab.local', name='Юлия · автор',
                          password_hash=hash_password(DEMO_PASSWORD))
            db.add(author)
            db.flush()
        if not db.scalar(select(User).where(User.email == 'player@questlab.local')):
            db.add(User(email='player@questlab.local', name='Исследователь',
                        password_hash=hash_password(DEMO_PASSWORD)))
        # Retire only the unchanged built-in 1.0 samples. Preserve every run
        # and every user-created/copy quest; published content is never rewritten.
        for code,title in LEGACY_TITLES.items():
            old = db.scalar(select(Quest).where(Quest.code == code, Quest.owner_id == author.id))
            if old and old.title == title:
                old.archived = True
        for story in STORIES:
            if db.scalar(select(Quest).where(Quest.code == story['code'])):
                continue
            quest = Quest(owner_id=author.id, code=story['code'], title=story['title'],
                          description=story['description'], category=story['category'],
                          minutes=story['minutes'], prologue=story['prologue'],
                          epilogue=story['epilogue'], published=True)
            db.add(quest)
            db.flush()
            for i, data in enumerate(story['steps']):
                db.add(Step(quest_id=quest.id, position=i, title=data['title'],
                            question=data['question'], answer=normalize_answer(data['answer']),
                            hint=data['hint'], reveal=data['reveal']))
        db.commit()
