class StepRangeIterator:
    def __init__(self, start, stop, step):
        if step == 0:
            raise ValueError("Шаг должен быть не 0")
        self.cur = start
        self.stop = stop
        self.step = step

    def __iter__(self):
        return self

    def __next__(self):
        if self.step > 0 and self.cur >= self.stop:
            raise StopIteration
        if self.step < 0 and self.cur <= self.stop:
            raise StopIteration
        value = self.cur
        self.cur += self.step
        return value


class StepRange:
    def __init__(self, start, stop, step):
        if step == 0:
            raise ValueError("Шаг должен быть не 0")
        self.start = start
        self.stop = stop
        self.step = step

    def __iter__(self):
        return StepRangeIterator(self.start, self.stop, self.step)

    def __len__(self):
        distance = self.stop - self.start
        if distance < 0:
            return 0
        return distance // abs(self.step)

    def __contains__(self, value):
        if not isinstance(value, int):
            return False
        if self.step > 0:
            flag = self.start <= value < self.stop
        else:
            flag = self.stop < value <= self.start
        return flag and (value - self.start) % self.step == 0

    def __repr__(self):
        return f"StepRange({self.start}, {self.stop}, {self.step})"


if __name__ == "__main__":
    for x in [(0, 5, 1), (5, 0, -1), (0, 0, 1), (0, 5, -1)]:
        numbers = StepRange(*x)
        print(numbers, list(numbers), len(numbers))

    numbers = StepRange(2, 11, 3)
    print(list(numbers))
    a = iter(numbers)
    b = iter(numbers)
    for it in (a, b, a, b):
        print(next(it), "Следующие значения:", a.cur, b.cur)

    numbers = StepRange(0, 1_000_000, 2)
    t = 999_998
    print("Проверка числа:", t in numbers)
    for count, value in enumerate(numbers, 1):
        if value == t:
            print("Проверок при обходе:", count)
            break
