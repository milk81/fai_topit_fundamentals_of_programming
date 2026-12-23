from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from functools import wraps
from statistics import mean
import logging
import sys
import tracemalloc

from .models import Student, Laboratory, Submission
from .exceptions import ValidationError, DuplicateError, NotFoundError

logger = logging.getLogger(__name__)


def logged(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            result = func(*args, **kwargs)
        except Exception:
            logger.exception('Ошибка: %s', func.__name__)
            raise
        logger.info('Выполнено: %s', func.__name__)
        return result
    return wrapper


class History:
    def __init__(self, submissions):
        self.items = tuple(submissions)

    def __iter__(self):
        return iter(self.items)

    def __len__(self):
        return len(self.items)

    def __getitem__(self, index):
        return self.items[index]


class Course:
    def __init__(self):
        self.students = {}
        self.labs = {}
        self.submissions = {}
        self.undo_stack = []
        self.snapshot = None

    def __len__(self):
        return len(self.students)

    def __iter__(self):
        return iter(tuple(self.students.values()))

    def __contains__(self, student_id):
        return student_id in self.students

    def __getitem__(self, student_id):
        return self.get_student(student_id)

    def state(self):
        return deepcopy((self.students, self.labs, self.submissions))

    def restore(self, state):
        self.students, self.labs, self.submissions = deepcopy(state)

    @contextmanager
    def transaction(self):
        before = self.state()
        try:
            yield
        except BaseException:
            self.restore(before)
            raise
        else:
            if self.state() != before:
                self.undo_stack.append(before)

    def create_snapshot(self):
        self.snapshot = self.state()

    def restore_snapshot(self):
        if self.snapshot is None:
            raise NotFoundError('Снимок не создан')
        with self.transaction():
            self.restore(self.snapshot)

    def undo(self):
        if not self.undo_stack:
            raise NotFoundError('Нет изменений для отмены')
        self.restore(self.undo_stack.pop())

    def get_student(self, student_id):
        if student_id not in self.students:
            raise NotFoundError(f'Студент {student_id} не найден')
        return self.students[student_id]

    def get_lab(self, lab_id):
        if lab_id not in self.labs:
            raise NotFoundError(f'Работа {lab_id} не найдена')
        return self.labs[lab_id]

    @logged
    def add_student(self, student):
        if student.student_id in self.students:
            raise DuplicateError('Студент уже зарегистрирован')
        self.students[student.student_id] = student

    def set_active(self, student_id, active):
        student = self.get_student(student_id)
        self.students[student_id] = replace(student, active=active)

    def list_students(self, sort_by='name'):
        keys = {
            'name': lambda s: s.full_name.casefold(),
            'group': lambda s: s.group.casefold(),
            'id': lambda s: s.student_id
        }
        if sort_by not in keys:
            raise ValidationError('Сортировка: name, group или id')
        return sorted(self.students.values(), key=lambda s: (keys[sort_by](s), s.student_id))

    def search_students(self, query):
        query = query.casefold()
        return [s for s in self.list_students()
                if any(query in x.casefold() for x in (s.full_name, s.student_id, s.group))]

    @logged
    def add_lab(self, lab):
        if lab.laboratory_id in self.labs:
            raise DuplicateError('Работа уже существует')
        self.labs[lab.laboratory_id] = lab

    def list_labs(self):
        return sorted(self.labs.values(), key=lambda lab: lab.laboratory_id)

    def search_labs(self, query):
        query = query.casefold()
        return [lab for lab in self.list_labs()
                if any(query in text.casefold() for text in
                       (lab.title, lab.description, *lab.tags))]

    def add_submission(self, submission):
        self.get_student(submission.student_id)
        lab = self.get_lab(submission.laboratory_id)
        if submission.score > lab.max_score:
            raise ValidationError('Результат превышает максимум работы')
        key = (submission.student_id, submission.laboratory_id)
        attempts = self.submissions.get(key, [])
        if submission.attempt != len(attempts) + 1:
            raise ValidationError('Неверный номер следующей попытки')
        self.submissions.setdefault(key, []).append(submission)

    @logged
    def submit(self, student_id, lab_id, score, comment=''):
        if not self.get_student(student_id).active:
            raise ValidationError('Студент деактивирован')
        self.get_lab(lab_id)
        attempt = len(self.submissions.get((student_id, lab_id), [])) + 1
        submission = Submission(student_id, lab_id, attempt, score, comment=comment)
        self.add_submission(submission)
        return submission

    def set_status(self, student_id, lab_id, attempt, status, comment=None):
        self.get_student(student_id)
        self.get_lab(lab_id)
        items = self.submissions.get((student_id, lab_id), [])
        if not 1 <= attempt <= len(items):
            raise NotFoundError('Попытка не найдена')
        old = items[attempt - 1]
        items[attempt - 1] = replace(old, status=status,
                                    comment=old.comment if comment is None else comment)

    def iter_submissions(self, student_id=None, lab_id=None):
        for (sid, lid), items in self.submissions.items():
            if (student_id is None or sid == student_id) and (lab_id is None or lid == lab_id):
                yield from items

    def history(self, student_id):
        self.get_student(student_id)
        return History(sorted(self.iter_submissions(student_id),
                              key=lambda s: (s.submitted_at, s.laboratory_id, s.attempt)))

    def best_score(self, student_id, lab_id=None, accepted_only=False):
        self.get_student(student_id)
        if lab_id is not None:
            self.get_lab(lab_id)
        return max((s.score for s in self.iter_submissions(student_id, lab_id)
                    if not accepted_only or s.status == 'accepted'), default=0)

    def average_score(self, student_id):
        self.get_student(student_id)
        scores = [s.score for s in self.iter_submissions(student_id)]
        return mean(scores) if scores else 0

    def missing(self, student_id):
        self.get_student(student_id)
        completed = {s.laboratory_id for s in self.iter_submissions(student_id)
                     if s.status == 'accepted'}
        return sorted(set(self.labs) - completed)

    def student_report(self, student_id):
        student = self.get_student(student_id)
        missing = self.missing(student_id)
        return {'id': student_id, 'name': student.full_name, 'group': student.group,
                'attempts': len(self.history(student_id)),
                'best': self.best_score(student_id),
                'average': self.average_score(student_id),
                'completed': len(self.labs) - len(missing),
                'total': len(self.labs), 'missing': missing}

    def iter_reports(self):
        for student_id in self.students:
            yield self.student_report(student_id)

    def group_report(self):
        groups = {}
        for report in self.iter_reports():
            groups.setdefault(report['group'], []).append(report)
        return {group: {'students': len(rows),
                        'attempts': sum(r['attempts'] for r in rows),
                        'best': max(r['best'] for r in rows),
                        'average': (sum(r['average'] * r['attempts'] for r in rows) /
                                    sum(r['attempts'] for r in rows)
                                    if any(r['attempts'] for r in rows) else 0),
                        'completed': sum(r['completed'] for r in rows),
                        'total': sum(r['total'] for r in rows)}
                for group, rows in groups.items()}

    def lab_report(self, lab_id):
        lab = self.get_lab(lab_id)
        rows = list(self.iter_submissions(lab_id=lab_id))
        distribution = {'0-24%': 0, '25-49%': 0, '50-74%': 0, '75-100%': 0}
        labels = list(distribution)
        for s in rows:
            distribution[labels[min(3, int(s.score / lab.max_score * 4))]] += 1
        return {'id': lab_id, 'attempts': len(rows),
                'best': max((s.score for s in rows), default=0),
                'average': mean(s.score for s in rows) if rows else 0,
                'completed': len({s.student_id for s in rows if s.status == 'accepted'}),
                'distribution': distribution}

    def top(self, n):
        if n <= 0:
            raise ValidationError('Количество должно быть положительным')
        maximum = sum(lab.max_score for lab in self.labs.values())
        rows = []
        for sid, student in self.students.items():
            score = sum(self.best_score(sid, lid, True) for lid in self.labs)
            rows.append((sid, student.full_name, round(100 * score / maximum, 8) if maximum else 0))
        rows.sort(key=lambda r: (-r[2], r[0]))
        if len(rows) <= n:
            return rows
        return [r for r in rows if r[2] >= rows[n - 1][2]]

    def memory(self):
        current, peak = tracemalloc.get_traced_memory()
        return {'students': len(self.students), 'labs': len(self.labs),
                'submissions': sum(map(len, self.submissions.values())),
                'student_dict_bytes': sys.getsizeof(self.students),
                'lab_dict_bytes': sys.getsizeof(self.labs),
                'submission_dict_bytes': sys.getsizeof(self.submissions),
                'attempt_lists_bytes': sum(map(sys.getsizeof, self.submissions.values())),
                'current_bytes': current, 'peak_bytes': peak}

    def memory_profile(self):
        if not tracemalloc.is_tracing():
            tracemalloc.start()
        def measure(func):
            before = tracemalloc.get_traced_memory()[0]
            tracemalloc.reset_peak()
            func()
            return max(0, tracemalloc.get_traced_memory()[1] - before)
        return {'list_peak_bytes': measure(lambda: list(self.iter_reports())),
                'generator_peak_bytes': measure(lambda: sum(1 for _ in self.iter_reports()))}
