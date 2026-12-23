class CourseError(Exception):
    pass


class ValidationError(CourseError):
    pass


class DuplicateError(CourseError):
    pass


class NotFoundError(CourseError):
    pass


class StorageError(CourseError):
    pass
