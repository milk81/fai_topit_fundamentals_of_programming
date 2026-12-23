import csv
import json
from dataclasses import asdict
from datetime import date, datetime
from pathlib import Path
import tempfile
import os

from .models import Student, Laboratory, Submission
from .services import Course
from .exceptions import CourseError, StorageError


def serialize(course):
    students = [asdict(s) | {'registered_at': s.registered_at.isoformat()}
                for s in course.students.values()]
    labs = [asdict(lab) | {'deadline': lab.deadline.isoformat(), 'tags': sorted(lab.tags)}
            for lab in course.labs.values()]
    submissions = [asdict(s) | {'submitted_at': s.submitted_at.isoformat()}
                   for s in course.iter_submissions()]
    return {'students': students, 'labs': labs, 'submissions': submissions}


def atomic_write(path, writer):
    path = Path(path)
    temp = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='',
                                         dir=path.parent, delete=False) as file:
            temp = Path(file.name)
            writer(file)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
    except (OSError, ValueError, TypeError) as error:
        raise StorageError(f'Ошибка сохранения: {error}') from error
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def save(course, path):
    atomic_write(path, lambda f: json.dump(serialize(course), f, ensure_ascii=False, indent=2))


def load(path):
    course = Course()
    path = Path(path)
    if not path.exists():
        return course
    try:
        with path.open(encoding='utf-8') as file:
            data = json.load(file)
        for row in data['students']:
            course.add_student(Student(**(row | {'registered_at': date.fromisoformat(row['registered_at'])})))
        for row in data['labs']:
            course.add_lab(Laboratory(**(row | {'deadline': date.fromisoformat(row['deadline'])})))
        for row in data['submissions']:
            course.add_submission(Submission(**(row | {'submitted_at': datetime.fromisoformat(row['submitted_at'])})))
    except (OSError, ValueError, TypeError, KeyError, CourseError) as error:
        raise StorageError(f'Ошибка загрузки: {error}') from error
    return course


def import_csv(course, path, kind):
    if kind not in ('students', 'submissions'):
        raise StorageError('Импорт: students или submissions')
    errors = []
    accepted = 0
    try:
        with open(path, encoding='utf-8-sig', newline='') as file:
            reader = csv.DictReader(file)
            required = {'student_id', 'full_name', 'group'} if kind == 'students' else {
                'student_id', 'laboratory_id', 'score'}
            if not reader.fieldnames or not required.issubset(reader.fieldnames):
                raise StorageError('Отсутствуют обязательные столбцы CSV')
            for row in reader:
                try:
                    if kind == 'students':
                        course.add_student(Student(row['student_id'], row['full_name'], row['group']))
                    else:
                        course.submit(row['student_id'], row['laboratory_id'],
                                      float(row['score']), row.get('comment') or '')
                    accepted += 1
                except (CourseError, TypeError, ValueError, KeyError) as error:
                    errors.append(f'Строка {reader.line_num}: {error}')
    except (OSError, csv.Error, UnicodeError) as error:
        raise StorageError(f'Ошибка импорта: {error}') from error
    return accepted, errors


def export_csv(course, path):
    def writer(file):
        fields = ['id', 'name', 'group', 'attempts', 'best', 'average', 'completed', 'total', 'missing']
        csv_writer = csv.DictWriter(file, fieldnames=fields)
        csv_writer.writeheader()
        for row in course.iter_reports():
            csv_writer.writerow(row | {'missing': ','.join(row['missing'])})

    atomic_write(path, writer)
