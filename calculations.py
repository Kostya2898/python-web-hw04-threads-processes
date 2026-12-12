import heapq
import math
import random
from functools import reduce
from operator import mul


def split_range(start: int, end: int, parts: int) -> list[tuple[int, int]]:
    total = end - start + 1
    if total <= 0:
        return [(start, end)]
    parts = max(1, min(parts, total))
    size, extra = divmod(total, parts)
    chunks = []
    current = start
    for index in range(parts):
        length = size + (1 if index < extra else 0)
        chunks.append((current, current + length - 1))
        current += length
    return chunks


def split_list(items: list, parts: int) -> list[list]:
    parts = max(1, min(parts, len(items)))
    size = math.ceil(len(items) / parts)
    return [items[i:i + size] for i in range(0, len(items), size)]


def product_range(start: int, end: int) -> int:
    result = 1
    for number in range(start, end + 1):
        result *= number
    return result


def multiply_all(numbers: list[int]) -> tuple[str, int]:
    value = reduce(mul, numbers, 1)
    text = str(value)
    return text, len(text)


def is_prime(number: int) -> bool:
    if number < 2:
        return False
    if number < 4:
        return True
    if number % 2 == 0 or number % 3 == 0:
        return False
    divisor = 5
    while divisor * divisor <= number:
        if number % divisor == 0 or number % (divisor + 2) == 0:
            return False
        divisor += 6
    return True


def primes_in_range(start: int, end: int) -> list[int]:
    return [number for number in range(start, end + 1) if is_prime(number)]


def random_matrices(size: int, seed: int) -> tuple[list[list[float]], list[list[float]]]:
    rng = random.Random(seed)
    a = [[rng.uniform(-10, 10) for _ in range(size)] for _ in range(size)]
    b = [[rng.uniform(-10, 10) for _ in range(size)] for _ in range(size)]
    return a, b


def multiply_rows(rows: list[list[float]], matrix: list[list[float]]) -> list[list[float]]:
    columns = list(zip(*matrix))
    return [[sum(x * y for x, y in zip(row, column)) for column in columns] for row in rows]


def chunk_stats(values: list[float]) -> tuple[int, float, float, list[float]]:
    count = len(values)
    mean = sum(values) / count
    m2 = sum((value - mean) ** 2 for value in values)
    return count, mean, m2, sorted(values)


def generated_chunk_stats(size: int, seed: int) -> tuple[int, float, float, list[float]]:
    rng = random.Random(seed)
    values = [rng.gauss(500, 150) for _ in range(size)]
    return chunk_stats(values)


def combine_stats(parts: list[tuple[int, float, float, list[float]]]) -> dict:
    count, mean, m2 = 0, 0.0, 0.0
    for part_count, part_mean, part_m2, _ in parts:
        delta = part_mean - mean
        total = count + part_count
        mean += delta * part_count / total
        m2 += part_m2 + delta * delta * count * part_count / total
        count = total

    merged = heapq.merge(*(values for *_, values in parts))
    middle = count // 2
    previous = current = None
    for index, value in enumerate(merged):
        previous, current = current, value
        if index == middle:
            break
    median = current if count % 2 else (previous + current) / 2

    minimum = min(values[0] for *_, values in parts)
    maximum = max(values[-1] for *_, values in parts)
    return {
        "count": count,
        "mean": round(mean, 6),
        "median": round(median, 6),
        "std_dev": round(math.sqrt(m2 / count), 6),
        "min": round(minimum, 6),
        "max": round(maximum, 6),
    }
