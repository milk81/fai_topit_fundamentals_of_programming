def consume(iterable) -> list:
    result = []
    it = iter(iterable)
    while True:
        try:
            value = next(it)
        except StopIteration:
            return result
        result.append(value)


def my_enumerate(iterable, start=0):
    for value in iterable:
        yield start, value
        start += 1


def my_zip(first, second):
    a = iter(first)
    b = iter(second)
    while True:
        try:
            x = next(a)
            y = next(b)
        except StopIteration:
            return
        yield x, y


if __name__ == "__main__":

    values = [10, 20, 30]
    it = iter(values)
    print(it is values)
    print(iter(it) is it)
    print(next(it))
    print(next(it))
    print(next(it))
    # print(next(it))  # StopIteration

    for x in (values, (1, 2), "abc", range(4)):
        print(consume(x))

    it = iter(values)
    next(it)
    print(consume(it), consume(it))
    print(consume(values), consume(values))

    for x in (values, "abc", (i * i for i in range(4))):
        print(list(my_enumerate(x, 1)))
    for x in (values, "abc", (i * i for i in range(4))):
        print(list(my_zip(x, "xy")))
