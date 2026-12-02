"""Funções puras de validação/normalização reutilizadas por schemas e serviços."""
import re

_NON_DIGITS = re.compile(r"\D")

# Numeração FDI: permanentes (11-18, 21-28, 31-38, 41-48) e decíduos (51-55, 61-65, 71-75, 81-85)
_PERMANENT = {q * 10 + n for q in (1, 2, 3, 4) for n in range(1, 9)}
_DECIDUOUS = {q * 10 + n for q in (5, 6, 7, 8) for n in range(1, 6)}
VALID_TEETH = frozenset(_PERMANENT | _DECIDUOUS)


def only_digits(value: str) -> str:
    return _NON_DIGITS.sub("", value or "")


def is_valid_cpf(cpf: str) -> bool:
    """Valida os dígitos verificadores de um CPF (somente dígitos, 11 posições)."""
    if len(cpf) != 11 or not cpf.isdigit() or cpf == cpf[0] * 11:
        return False
    for size in (9, 10):
        total = sum(int(cpf[i]) * (size + 1 - i) for i in range(size))
        check = (total * 10 % 11) % 10
        if check != int(cpf[size]):
            return False
    return True


def is_valid_tooth(number: int) -> bool:
    return number in VALID_TEETH


def is_institutional_email(email: str, domains: tuple[str, ...] | list[str]) -> bool:
    """True se o e-mail pertence a um dos domínios institucionais (ou a um subdomínio deles).

    Ex.: com `sempreuninassau.com.br`, aceita `123456@sempreuninassau.com.br` e
    `ana@aluno.sempreuninassau.com.br`, mas recusa `x@sempreuninassau.com.br.evil.com`.
    """
    _, _, domain = (email or "").strip().lower().rpartition("@")
    if not domain:
        return False
    return any(domain == d or domain.endswith(f".{d}") for d in domains)
