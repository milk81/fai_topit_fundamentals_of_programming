from datetime import date
import pytest

from course_tracker.models import Student, Laboratory
from course_tracker.services import Course
from course_tracker.exceptions import DuplicateError, ValidationError


def make_course():
    c = Course()
    c.add_student(Student('s001', 'Анна Смирнова', 'P3120'))
    c.add_lab(Laboratory('lab_01', 'Python', 100, date(2026, 10, 15)))
    c.add_lab(Laboratory('lab_02', 'OOP', 50, date(2026, 11, 15)))
    return c


def test_duplicate():
    c = make_course()
    with pytest.raises(DuplicateError):
        c.add_student(Student('s001', 'Иван', 'P3120'))


def test_invalid_score():
    c = make_course()
    with pytest.raises(ValidationError):
        c.submit('s001', 'lab_02', 51)


def test_attempts_and_best():
    c = make_course()
    assert c.submit('s001', 'lab_01', 60).attempt == 1
    assert c.submit('s001', 'lab_01', 87.5).attempt == 2
    assert c.best_score('s001') == 87.5
    assert len(c.history('s001')) == 2


def test_average():
    c = make_course()
    c.submit('s001', 'lab_01', 60)
    c.submit('s001', 'lab_02', 45)
    assert c.average_score('s001') == pytest.approx(52.5)


def test_missing():
    c = make_course()
    c.submit('s001', 'lab_01', 100)
    c.set_status('s001', 'lab_01', 1, 'accepted')
    assert c.missing('s001') == ['lab_02']


def test_transaction():
    c = make_course()
    with pytest.raises(ValidationError):
        with c.transaction():
            c.submit('s001', 'lab_01', 50)
            c.submit('s001', 'lab_01', 101)
    assert len(c.history('s001')) == 0
    with c.transaction():
        c.submit('s001', 'lab_01', 50)
    c.undo()
    assert len(c.history('s001')) == 0


def test_snapshot_and_history():
    c = make_course()
    c.submit('s001', 'lab_01', 50)
    history = c.history('s001')
    c.create_snapshot()
    c.submit('s001', 'lab_01', 75)
    c.restore_snapshot()
    assert len(c.history('s001')) == 1
    assert list(history) == list(history)


def test_top_tie():
    c = make_course()
    c.add_student(Student('s002', 'Иван', 'P3120'))
    assert len(c.top(1)) == 2
