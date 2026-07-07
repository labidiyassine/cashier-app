import random


def _ean13_check_digit(digits12):
    total = 0
    for i, d in enumerate(digits12):
        total += int(d) * (1 if i % 2 == 0 else 3)
    return (10 - (total % 10)) % 10


def generate_ean13():
    """Generate a random, well-formed EAN-13 barcode (as a string of 13 digits)."""
    digits12 = "".join(str(random.randint(0, 9)) for _ in range(12))
    check = _ean13_check_digit(digits12)
    return digits12 + str(check)


def generate_unique_barcode(exists_fn, max_attempts=20):
    """
    Generate an EAN-13 barcode guaranteed not to collide with an existing one.
    `exists_fn(barcode) -> bool` should check the database.
    """
    for _ in range(max_attempts):
        candidate = generate_ean13()
        if not exists_fn(candidate):
            return candidate
    raise RuntimeError("Could not generate a unique barcode, try again.")
