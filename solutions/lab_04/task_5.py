from abc import ABC, abstractmethod
from datetime import date, datetime
from statistics import mean
from task_4 import Course, Student, Submission

class CourseEvent():
    def __init__(self):
        self.created_at = datetime.now().astimezone()

    @property
    @abstractmethod
    def student_id(self):
        sutdent_id

    @abstractmethod
    def describe(self):
        describe


class SubmissionEvent(CourseEvent):
    def __init__(self, submission):
        super().__init__()
        self.submission = submission

    @property
    def student_id(self):
        return self.submission.student_id

    def describe(self):
        work = self.submission
        return f"Сдача {work.laboratory_id}, попытка {work.attempt}, балл {work.score}"


class AttendanceEvent(CourseEvent):
    def __init__(self, student_id, lesson):
        super().__init__()
        self._student_id = student_id
        self.lesson = lesson

    @property
    def student_id(self):
        return self._student_id

    def describe(self):
        return f"Посещение занятия «{self.lesson}»"


class CommentEvent(CourseEvent):
    def __init__(self, student_id, text):
        super().__init__()
        self._student_id = student_id
        self.text = text

    @property
    def student_id(self):
        return self._student_id

    def describe(self):
        return f"Комментарий: {self.text}"


class DeadlineEvent(CourseEvent):
    def __init__(self, student_id, laboratory_id, deadline):
        super().__init__()
        self._student_id = student_id
        self.laboratory_id = laboratory_id
        self.deadline = deadline

    @property
    def student_id(self):
        return self._student_id

    def describe(self):
        return f"Срок сдачи {self.laboratory_id}: {self.deadline:%d.%m.%Y}"


class CourseJournal:
    def __init__(self):
        self._events = []

    def add_event(self, event: CourseEvent):
        self._events.append(event)

    def __len__(self):
        return len(self._events)

    def __iter__(self):
        return iter(self._events)

    def __getitem__(self, index):
        return self._events[index]

    def __str__(self):
        return f"Событий в журнале: {len(self)}"

    def __repr__(self):
        return f"CourseJournal(summary={self.summary()!r})"

    def events_for_student(self, student_id):
        for event in self:
            if event.student_id == student_id:
                yield event

    def events_by_type(self, event_type):
        for event in self:
            if isinstance(event, event_type):
                yield event

    def summary(self):
        counts = {}
        for event in self:
            name = type(event).__name__
            counts[name] = counts.get(name, 0) + 1
        return counts


def render_timeline(events):
    return "\n".join(
        f"{event.created_at:%d.%m.%Y %H:%M:%S} | {event.student_id} | {event.describe()}"
        for event in events
    )


class ScoreView:
    def __init__(self, journal):
        self.journal = journal

    def __iter__(self):
        for event in self.journal:
            if isinstance(event, SubmissionEvent):
                yield event.submission.score


class FilteredJournalView:
    def __init__(self, journal, predicate):
        self.journal = journal
        self.predicate = predicate

    def __iter__(self):
        for event in self.journal:
            if self.predicate(event):
                yield event


def is_attendance(event):
    return isinstance(event, AttendanceEvent)


if __name__ == "__main__":
    course = Course()
    journal = CourseJournal()
    for student_id, name in [("s1", "Валера"), ("s2", "Дима"), ("s3", "Ванек")]:
        course.add_student(Student(student_id, name))
        journal.add_event(AttendanceEvent(student_id, "Итераторы"))

    for work in [
        Submission("s1", "lab_1", 1, 75),
        Submission("s2", "lab_1", 1, 90),
        Submission("s1", "lab_1", 2, 95),
        Submission("s3", "lab_1", 1, 85),
    ]:
        course.submit(work)
        journal.add_event(SubmissionEvent(work))

    journal.add_event(CommentEvent("s1", "kek"))
    journal.add_event(CommentEvent("s2", "lol"))
    journal.add_event(DeadlineEvent("s3", "lab_2", date(2026, 12, 20)))

    print(journal, repr(journal))
    print(render_timeline(journal))
    print(render_timeline(journal.events_for_student("s1")))
    print(render_timeline(journal.events_by_type(CommentEvent)))
    print(journal[0].describe())
    print(render_timeline(journal[1:4]))

    scores = ScoreView(journal)
    print("Минимум, максимум и среднее:", min(scores), max(scores), mean(scores))
    visits = FilteredJournalView(journal, is_attendance)
    print(render_timeline(visits))
    print(render_timeline(visits))
    print(render_timeline(FilteredJournalView(journal, lambda event: event.student_id == "s2")))
