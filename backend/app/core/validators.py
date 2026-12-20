import re


def clean_required_text(value: str) -> str:
    value = value.strip()

    if not value:
        raise ValueError("Поле не может быть пустым")

    return value


def validate_phone(value: str) -> str:
    value = value.strip()

    if not re.fullmatch(r"[0-9+\-()\s]+", value):
        raise ValueError(
            "Телефон может содержать только цифры, пробелы и символы + - ( )"
        )

    digits = re.sub(r"\D", "", value)

    if not 7 <= len(digits) <= 15:
        raise ValueError("Телефон должен содержать от 7 до 15 цифр")

    return value
