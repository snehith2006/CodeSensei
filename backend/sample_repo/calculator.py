"""A simple calculator module."""


def add(a: float, b: float) -> float:
    """Returns the sum of two numbers."""
    return a + b


def subtract(a: float, b: float) -> float:
    """Returns the difference of two numbers."""
    return a - b


def multiply(a: float, b: float) -> float:
    """Returns the product of two numbers."""
    return a * b


def divide(a: float, b: float) -> float:
    """
    Divides a by b.
    Raises ValueError if b is zero to avoid ZeroDivisionError.
    """
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b