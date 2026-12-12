from typing import Annotated, Any, Literal, Union

from pydantic import BaseModel, Field, model_validator

MAX_FACTORIAL = 1000
MAX_PRIME_LIMIT = 2_000_000
MAX_MATRIX_SIZE = 200
MAX_ARRAY_SIZE = 2_000_000
MAX_NUMBERS = 200_000


class FactorialRequest(BaseModel):
    operation: Literal["factorial"]
    n: int = Field(ge=0, le=MAX_FACTORIAL, examples=[1000])


class PrimesRequest(BaseModel):
    operation: Literal["primes"]
    start: int = Field(0, ge=0, examples=[1])
    end: int = Field(le=MAX_PRIME_LIMIT, examples=[500_000])

    @model_validator(mode="after")
    def check_range(self):
        if self.end < self.start:
            raise ValueError("end має бути більшим або рівним start")
        return self


class MatrixRequest(BaseModel):
    operation: Literal["matrix"]
    size: int = Field(ge=1, le=MAX_MATRIX_SIZE, examples=[150])
    seed: int = 42


class StatsRequest(BaseModel):
    operation: Literal["stats"]
    size: int | None = Field(None, ge=1, le=MAX_ARRAY_SIZE, examples=[1_000_000])
    numbers: list[float] | None = Field(None, max_length=MAX_NUMBERS)
    seed: int = 42

    @model_validator(mode="after")
    def check_source(self):
        if not self.numbers and not self.size:
            raise ValueError("Передайте size для випадкового масиву або список numbers")
        return self


CalculationRequest = Annotated[
    Union[FactorialRequest, PrimesRequest, MatrixRequest, StatsRequest],
    Field(discriminator="operation"),
]


class CalculationResponse(BaseModel):
    operation: str
    params: dict[str, Any]
    result: dict[str, Any]
    processes_used: int
    chunks: int
    execution_time_ms: float
