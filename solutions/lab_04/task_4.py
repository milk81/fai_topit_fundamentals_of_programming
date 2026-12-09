from dataclasses import dataclass


@dataclass(frozen=True)
class Submission:
    student_id: str
    laboratory_id: str
    attempt: int
    score: float
    comment: str = ""
    def __post_init__(self) -> None:
        if not self.student_id.strip() or not self.laboratory_id.strip():
            raise ValueError("Укажи идентификаторы студента и работы")
        if self.attempt <= 0:
            raise ValueError("Номер попытки должен быть положительным")
        if not 0 <= self.score <= 100:
            raise ValueError("Балл должен быть от 0 до 100")


class Student:
    def __init__(self, student_id: str, name: str) -> None:
        if not self.is_valid_id(student_id) or not name.strip():
            raise ValueError("Укажи идентификатор и имя студента")
        self.student_id = student_id
        self.name = name
        self._submissions: list[Submission] = []

    @staticmethod
    def is_valid_id(student_id):
        return bool(student_id.strip())

    @classmethod
    def from_full_name(cls, student_id, full_name):
        return cls(student_id, " ".join(full_name.split()))

    def add_submission(self, submission):
        if submission.student_id != self.student_id:
            raise ValueError("Работа принадлежит другому студенту")
        self._submissions.append(submission)

    @property
    def submissions(self):
        return tuple(self._submissions)

    @property
    def average_score(self):
        if not self._submissions:
            return 0.0
        return sum(work.score for work in self) / len(self)

    def best_score(self, laboratory_id):
        return max((work.score for work in self if work.laboratory_id == laboratory_id),
                   default=None)

    def sorted_submissions(self):
        return sorted(self, key=lambda work: (work.attempt, work.score))

    def __len__(self):
        return len(self._submissions)

    def __iter__(self):
        return iter(self._submissions)

    def __str__(self):
        return f"{self.name}, попыток: {len(self)}, средний балл: {self.average_score:.2f}"

    def __repr__(self):
        return f"Student(student_id={self.student_id!r}, name={self.name!r})"


class Course:
    def __init__(self):
        self._students: dict[str, Student] = {}

    def add_student(self, student):
        if student.student_id in self:
            raise ValueError("Студент уже зарегистрирован")
        self._students[student.student_id] = student

    def get_student(self, student_id):
        return self._students[student_id]

    def submit(self, submission):
        self.get_student(submission.student_id).add_submission(submission)

    def top_students(self, limit=3):
        if limit < 0:
            raise ValueError("Количество студентов не может быть отрицательным")
        return sorted(self, key=lambda student: student.average_score, reverse=True)[:limit]

    def __contains__(self, student_id):
        return student_id in self._students

    def __len__(self):
        return len(self._students)

    def __iter__(self):
        return iter(self._students.values())


if __name__ == "__main__":
    course = Course()
    student = Student.from_full_name("s1", "Валера  Йомайо")
    course.add_student(student)
    course.add_student(Student("s2", "Дмитрий"))
    course.submit(Submission("s1", "lab_1", 1, 70))
    course.submit(Submission("s1", "lab_1", 2, 95))
    course.submit(Submission("s1", "lab_2", 1, 85))
    course.submit(Submission("s2", "lab_2", 1, 90))
    print(len(course), "s1" in course, list(course))
    print(student, student.best_score("lab_1"))
    print(student.sorted_submissions())
    print(student.submissions)
    print(next(iter(student)) == Submission("s1", "lab_1", 1, 70))
    print(course.top_students())
