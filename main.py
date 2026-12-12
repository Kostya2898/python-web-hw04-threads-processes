import asyncio
import os
import time
from concurrent.futures import ProcessPoolExecutor
from contextlib import asynccontextmanager

from fastapi import FastAPI, Path

import calculations as calc
from aggregator import collect_dashboard
from schemas import (
    CalculationRequest,
    CalculationResponse,
    FactorialRequest,
    MatrixRequest,
    PrimesRequest,
    StatsRequest,
)

WORKERS = max(2, min(4, os.cpu_count() or 2))

SPLIT_THRESHOLDS = {
    "factorial": 300,
    "primes": 50_000,
    "matrix": 40,
    "stats": 100_000,
}

pool: ProcessPoolExecutor | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global pool
    pool = ProcessPoolExecutor(max_workers=WORKERS)
    yield
    pool.shutdown(cancel_futures=True)


app = FastAPI(title="Потоки та процеси", lifespan=lifespan)


async def in_process(func, *args):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(pool, func, *args)


async def in_processes(func, args_list):
    return await asyncio.gather(*(in_process(func, *args) for args in args_list))


def parts_for(operation: str, amount: int) -> int:
    return WORKERS if amount >= SPLIT_THRESHOLDS[operation] else 1


async def run_factorial(request: FactorialRequest) -> tuple[dict, int]:
    chunks = calc.split_range(1, request.n, parts_for("factorial", request.n))
    partials = await in_processes(calc.product_range, chunks)
    value, digits = await in_process(calc.multiply_all, partials)
    return {"n": request.n, "digits": digits, "value": value}, len(chunks)


async def run_primes(request: PrimesRequest) -> tuple[dict, int]:
    span = request.end - request.start + 1
    chunks = calc.split_range(request.start, request.end, parts_for("primes", span))
    parts = await in_processes(calc.primes_in_range, chunks)
    primes = [number for part in parts for number in part]
    result = {"count": len(primes), "first": primes[:20], "last": primes[-20:]}
    if len(primes) <= 1000:
        result["primes"] = primes
    return result, len(chunks)


async def run_matrix(request: MatrixRequest) -> tuple[dict, int]:
    a, b = await in_process(calc.random_matrices, request.size, request.seed)
    row_chunks = calc.split_list(a, parts_for("matrix", request.size))
    parts = await in_processes(calc.multiply_rows, [(rows, b) for rows in row_chunks])
    product = [row for part in parts for row in part]

    flat = [value for row in product for value in row]
    result = {
        "shape": [request.size, request.size],
        "trace": round(sum(product[i][i] for i in range(request.size)), 4),
        "sum": round(sum(flat), 4),
        "min": round(min(flat), 4),
        "max": round(max(flat), 4),
        "preview": [[round(v, 3) for v in row[:3]] for row in product[:3]],
    }
    if request.size <= 10:
        result["matrix"] = [[round(v, 4) for v in row] for row in product]
    return result, len(row_chunks)


async def run_stats(request: StatsRequest) -> tuple[dict, int]:
    if request.numbers:
        chunks = calc.split_list(request.numbers, parts_for("stats", len(request.numbers)))
        parts = await in_processes(calc.chunk_stats, [(chunk,) for chunk in chunks])
    else:
        sizes = calc.split_range(1, request.size, parts_for("stats", request.size))
        args = [(end - start + 1, request.seed + index) for index, (start, end) in enumerate(sizes)]
        parts = await in_processes(calc.generated_chunk_stats, args)
    result = await in_process(calc.combine_stats, parts)
    result["source"] = "numbers" if request.numbers else "random"
    return result, len(parts)


RUNNERS = {
    "factorial": run_factorial,
    "primes": run_primes,
    "matrix": run_matrix,
    "stats": run_stats,
}


@app.get("/user-dashboard/{user_id}")
def user_dashboard(user_id: int = Path(ge=1)):
    return collect_dashboard(user_id)


@app.post("/calculate", response_model=CalculationResponse)
async def calculate(request: CalculationRequest):
    started = time.perf_counter()
    result, chunks = await RUNNERS[request.operation](request)
    return CalculationResponse(
        operation=request.operation,
        params=request.model_dump(exclude={"operation", "numbers"}, exclude_none=True),
        result=result,
        processes_used=min(chunks, WORKERS),
        chunks=chunks,
        execution_time_ms=round((time.perf_counter() - started) * 1000, 2),
    )


@app.get("/")
def root():
    return {
        "endpoints": ["/user-dashboard/{user_id}", "POST /calculate"],
        "workers": WORKERS,
        "docs": "/docs",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
