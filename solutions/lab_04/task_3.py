from itertools import islice
import tracemalloc
def read_measurements(lines):
    for line in lines:
        if line.strip():
            yield float(line)


def filter_range(values, minimum, maximum):
    for value in values:
        if minimum <= value <= maximum:
            yield value


def moving_average(values, window_size):
    if window_size <= 0:
        raise ValueError("Размер окна должен быть положительным")
    l = 0
    r = 0
    total = 0.0
    for value in values:
        if r - l + 1 == window_size:
            total -= values[l]
            l += 1
        r += 1
        total += value
        if r - l + 1 == window_size:
            yield total / window_size


def take(n, iterable):
    yield islice(iterable, n)


def drop(n, iterable):
    yield islice(iterable, n, None)


def batch(iterable, size):
    if size <= 0:
        raise ValueError("Размер группы должен быть положительным")
    it = iter(iterable)
    while group := list(islice(it, size)):
        yield group


def pipeline(lines):
    return moving_average(filter_range(read_measurements(lines), 0, 20), 2)


def list_pipeline(lines):
    numbers = list(read_measurements(lines))
    filtered = list(filter_range(numbers, 0, 20))
    return list(moving_average(filtered, 2))


def peak_memory(process):
    tracemalloc.start()
    try:
        sum(process(str(i % 21) for i in range(100_000)))
        return tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()


if __name__ == "__main__":
    raw_lines = ["10.0", "", "12.5", "100.0", "11.5", "13.0", "9.5"]
    values = pipeline(raw_lines)
    print(next(values), next(values))
    print(list(values))
    print(list(values))
    print(list(pipeline(raw_lines)))

    print([i * i for i in range(1, 21, 2)])
    print({len(line) for line in raw_lines if line})
    print({i: i * i for i in range(1, 11)})
    print(sum(i * i for i in range(1_000_000)))

    print(list(batch(take(3, drop(1, pipeline(raw_lines))), 2)))
    print("Пик памяти, байт")
    print("Генераторы:", peak_memory(pipeline))
    print("Списки:", peak_memory(list_pipeline))
