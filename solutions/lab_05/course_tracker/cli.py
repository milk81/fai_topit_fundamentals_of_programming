from datetime import date
import logging
from pathlib import Path
import shlex
import tracemalloc

from .exceptions import CourseError, ValidationError
from .models import Student, Laboratory
from .storage import load, save, import_csv, export_csv

HELP = """
help — показать список команд
exit — сохранить данные и выйти

student add <id> "<имя>" <группа> — добавить студента
student list — вывести список студентов
student show <id> — показать информацию о студенте
student deactivate <id> — деактивировать студента
student activate <id> — активировать студента
student search <запрос> — найти студента

lab add <id> "<название>" <макс. балл> <дата> <теги> — добавить работу
lab list — вывести список работ
lab show <id> — показать информацию о работе
lab search <запрос> — найти работу

submit <id студента> <id работы> <балл> — добавить попытку
submission accept <id студента> <id работы> <номер попытки> — принять попытку
submission reject <id студента> <id работы> <номер попытки> — отклонить попытку
history <id студента> — показать историю попыток

report student <id> — статистика студента
report group — статистика по группам
report lab <id> — статистика лабораторной работы
report missing — список несданных работ
top <n> — вывести n лучших студентов

import students <путь.csv> — импортировать студентов
import submissions <путь.csv> — импортировать попытки
export json <путь.json> — экспортировать данные в JSON
export csv <путь.csv> — экспортировать отчёт в CSV
save — сохранить состояние программы

snapshot create — создать снимок состояния
snapshot restore — восстановить снимок
undo — отменить последнее изменение

memory — показать потребление памяти
memory profile — сравнить память списка и генератора
"""


def show_student(s):
    print(f'{s.student_id} | {s.full_name} | {s.group} | {s.registered_at} | '
          f'{"активен" if s.active else "неактивен"}')


def show_lab(lab):
    print(f'{lab.laboratory_id} | {lab.title} | {lab.max_score:g} | {lab.deadline} | '
          f'{", ".join(sorted(lab.tags))} | {lab.description}')


def show_report(report):
    labels = {'id': 'ID', 'name': 'Имя', 'group': 'Группа', 'attempts': 'Попыток',
              'best': 'Лучший результат', 'average': 'Средний результат',
              'completed': 'Выполнено работ', 'total': 'Всего работ',
              'missing': 'Несданные работы', 'students': 'Студентов',
              'distribution': 'Распределение'}
    for key, value in report.items():
        print(f'{labels.get(key, key)}: {value:.2f}' if isinstance(value, float)
              else f'{labels.get(key, key)}: {value}')


class CLI:
    def __init__(self, course, path):
        self.course = course
        self.path = path

    def execute(self, args):
        c = self.course
        match args:
            case []:
                pass
            case ['help']:
                print(HELP)
            case ['exit']:
                save(c, self.path)
                print('Работа завершена.')
                return False
            case ['save']:
                save(c, self.path)
                print('Данные сохранены.')
            case ['student', 'add', sid, name, group]:
                with c.transaction():
                    c.add_student(Student(sid, name, group))
                print(f'Студент {sid} добавлен.')
            case ['student', 'list'] | ['student', 'list', _]:
                for s in c.list_students(args[2] if len(args) == 3 else 'name'):
                    show_student(s)
            case ['student', 'show', sid]:
                show_student(c.get_student(sid))
            case ['student', ('activate' | 'deactivate') as action, sid]:
                with c.transaction():
                    c.set_active(sid, action == 'activate')
                print('Активность изменена.')
            case ['student', 'search', query]:
                for s in c.search_students(query):
                    show_student(s)
            case ['lab', 'add', lid, title, maximum, deadline, tags, *description] if len(description) <= 1:
                with c.transaction():
                    c.add_lab(Laboratory(lid, title, float(maximum), date.fromisoformat(deadline),
                                         tags.split(',') if tags else [],
                                         description[0] if description else ''))
                print(f'Лабораторная работа {lid} добавлена.')
            case ['lab', 'list']:
                for lab in c.list_labs():
                    show_lab(lab)
            case ['lab', 'show', lid]:
                show_lab(c.get_lab(lid))
            case ['lab', 'search', query]:
                for lab in c.search_labs(query):
                    show_lab(lab)
            case ['submit', sid, lid, score, *comment] if len(comment) <= 1:
                with c.transaction():
                    s = c.submit(sid, lid, float(score), comment[0] if comment else '')
                print(f'Сохранена попытка № {s.attempt}.')
            case ['submission', ('accept' | 'reject') as action, sid, lid, attempt, *comment] if len(comment) <= 1:
                with c.transaction():
                    c.set_status(sid, lid, int(attempt),
                                 'accepted' if action == 'accept' else 'rejected',
                                 comment[0] if comment else None)
                print('Статус попытки изменён.')
            case ['history', sid]:
                for s in c.history(sid):
                    print(f'{s.laboratory_id} | № {s.attempt} | {s.score:g} | '
                          f'{s.status} | {s.submitted_at.isoformat(sep=" ", timespec="seconds")} | {s.comment}')
            case ['report', 'student', sid]:
                show_report(c.student_report(sid))
            case ['report', 'group']:
                for group, report in c.group_report().items():
                    print(group)
                    show_report(report)
            case ['report', 'lab', lid]:
                show_report(c.lab_report(lid))
            case ['report', 'missing']:
                for s in c:
                    print(f'{s.full_name}: {", ".join(c.missing(s.student_id)) or "нет"}')
            case ['top', number]:
                rank = 0
                prev = None
                for index, (sid, name, score) in enumerate(c.top(int(number)), 1):
                    if score != prev:
                        rank = index
                    prev = score
                    print(f'{rank}. {sid} | {name} | {score:.2f}%')
            case ['import', kind, filename]:
                with c.transaction():
                    accepted, errors = import_csv(c, filename, kind)
                print(f'Принято: {accepted}; отклонено: {len(errors)}')
                for error in errors:
                    print(error)
            case ['export', 'json', filename]:
                save(c, filename)
                print('JSON экспортирован.')
            case ['export', 'csv', filename]:
                export_csv(c, filename)
                print('CSV экспортирован.')
            case ['snapshot', 'create']:
                c.create_snapshot()
                print('Снимок создан.')
            case ['snapshot', 'restore']:
                c.restore_snapshot()
                print('Снимок восстановлен.')
            case ['undo']:
                c.undo()
                print('Изменение отменено.')
            case ['memory']:
                show_report(c.memory())
            case ['memory', 'profile']:
                show_report(c.memory_profile())
            case _:
                raise ValidationError('Неизвестная команда или неверные аргументы. Введите help.')
        return True

    def run(self):
        print('CourseTracker 1.0\nВведите help для просмотра команд.\n')
        while True:
            try:
                args = shlex.split(input('course-tracker> '))
                if self.execute(args) is False:
                    break
            except EOFError:
                save(self.course, self.path)
                break
            except KeyboardInterrupt:
                print('\nВведите exit для завершения.')
            except (CourseError, ValueError, OSError) as error:
                logging.warning('%s', error)
                print(f'Ошибка: {error}')


def main():
    logging.basicConfig(filename='course_tracker.log', level=logging.INFO,
                        format='%(asctime)s %(levelname)s %(message)s', encoding='utf-8')
    tracemalloc.start()
    path = Path('data/course.json')
    try:
        course = load(path)
        CLI(course, path).run()
    except CourseError as error:
        logging.error('%s', error)
        print(f'Ошибка: {error}')
