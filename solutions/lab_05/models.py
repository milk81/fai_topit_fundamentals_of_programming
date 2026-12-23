from dataclasses import dataclass, field
from datetime import date, datetime
from math import isfinite

from .exceptions import ValidationError


def check_text(value, name):
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f'{name} не может быть пустым')


@dataclass(frozen=True)
class Student:
    student_id: str
    full_name: str
    group: str
    registered_at: date = field(default_factory=date.today)
    active: bool = True

    def __post_init__(self):
        check_text(self.student_id, 'Идентификатор')
        check_text(self.full_name, 'Имя')
        check_text(self.group, 'Группа')
        if any(c.isspace() for c in self.student_id):
            raise ValidationError('Идентификатор содержит пробелы')
        if type(self.registered_at) is not date:
            raise ValidationError('Некорректная дата регистрации')
        if type(self.active) is not bool:
            raise ValidationError('Некорректная активность')


@dataclass(frozen=True)
class Laboratory:
    laboratory_id: str
    title: str
    max_score: float
    deadline: date
    tags: frozenset = field(default_factory=frozenset)
    description: str = ''

    def __post_init__(self):
        check_text(self.laboratory_id, 'Идентификатор')
        check_text(self.title, 'Название')
        if not isfinite(self.max_score) or self.max_score <= 0:
            raise ValidationError('Максимальный результат должен быть положительным')
        if type(self.deadline) is not date:
            raise ValidationError('Некорректный срок сдачи')
        tags = frozenset(tag.strip().casefold() for tag in self.tags)
        if '' in tags:
            raise ValidationError('Пустой тег')
        object.__setattr__(self, "tags", tags)


@dataclass(frozen=True)
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    submitted_at: datetime = field(default_factory=datetime.now)
    comment: str = ''
    status: str = 'submitted'

    def __post_init__(self):
        check_text(self.student_id, 'Идентификатор студента')
        check_text(self.laboratory_id, 'Идентификатор работы')
        if type(self.attempt) is not int or self.attempt <= 0:
            raise ValidationError('Номер попытки должен быть положительным')
        if not isfinite(self.score) or self.score < 0:
            raise ValidationError('Некорректный результат')
        if not isinstance(self.submitted_at, datetime):
            raise ValidationError('Некорректная дата сдачи')
        if self.status not in ('submitted', 'accepted', 'rejected'):
            raise ValidationError('Неизвестный статус')
