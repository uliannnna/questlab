from pydantic import BaseModel, Field, ConfigDict, field_validator, SecretStr
import re


class StrictModel(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra='forbid')


class Credentials(StrictModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=10, max_length=128)

    @field_validator('email')
    @classmethod
    def email_format(cls, value):
        if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
            raise ValueError('Некорректный адрес почты')
        return value.casefold()


class Registration(Credentials):
    name: str = Field(min_length=2, max_length=80)


class StepInput(StrictModel):
    title: str = Field(min_length=2, max_length=100)
    question: str = Field(min_length=5, max_length=4000)
    answer: str = Field(min_length=1, max_length=200)
    hint: str = Field(default='', max_length=1000)
    reveal: str = Field(default='', max_length=2500)


class QuestInput(StrictModel):
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=10, max_length=2000)
    prologue: str = Field(default='', max_length=6000)
    epilogue: str = Field(default='', max_length=6000)
    category: str = Field(default='Логика')
    minutes: int = Field(default=15, ge=1, le=180)
    steps: list[StepInput] = Field(min_length=1, max_length=30)

    @field_validator('category')
    @classmethod
    def category_value(cls, value):
        for category in ['Логика', 'Технологии', 'Обучение', 'Приключение', 'Детектив', 'Фантастика', 'Мистика']:
            if value.casefold()==category.casefold():return category
        raise ValueError('Неизвестная категория')


def quest_generation_schema(step_count):
    """Small provider grammar; full constraints are validated by QuestInput afterwards."""
    full=QuestInput.model_json_schema()
    def simplify(node):
        if '$ref' in node:
            return simplify(full['$defs'][node['$ref'].rsplit('/',1)[1]])
        result={key:node[key] for key in ('type','additionalProperties') if key in node}
        if 'properties' in node:
            result['properties']={name:simplify(value) for name,value in node['properties'].items()}
            result['required']=list(result['properties'])
        if 'items' in node:result['items']=simplify(node['items'])
        return result
    schema=simplify(full)
    schema['properties']['category']['enum']=['Логика','Технологии','Обучение','Приключение','Детектив','Фантастика','Мистика']
    schema['properties']['steps'].update(minItems=step_count,maxItems=step_count)
    return schema


class JoinInput(StrictModel):
    code: str = Field(min_length=4, max_length=16)


class AnswerInput(StrictModel):
    step_id: int = Field(ge=1)
    answer: str = Field(min_length=1, max_length=200)


class HintInput(StrictModel):
    step_id: int = Field(ge=1)


class AIDraftInput(StrictModel):
    theme: str = Field(min_length=10, max_length=2000)
    genre: str = Field(default='Детектив')
    step_count: int = Field(default=4, ge=3, le=8)
    instruction: str = Field(default='', max_length=2000)
    draft: QuestInput | None = None


class AIHintInput(HintInput):
    question: str = Field(default='Помоги понять, с чего начать, без готового ответа.', max_length=600)


class AIConnectionInput(StrictModel):
    authorization_key: SecretStr
    scope: str = Field(default='GIGACHAT_API_PERS', pattern='^GIGACHAT_API_(PERS|B2B|CORP)$')
