"""Generation of zero-padded identifiers such as S-001 or TQ-012."""

from dominio.constantes import DIGITOS_ID

# Largest number that fits in DIGITOS_ID digits (999 for 3 digits).
MAX_NUMERO_ID = 10 ** DIGITOS_ID - 1


def formatear_id(prefijo, numero):
    """Return '<prefijo>-<numero>' with the number zero-padded to DIGITOS_ID digits."""
    if isinstance(numero, bool) or not isinstance(numero, int):
        raise TypeError("numero must be an int")
    if not 1 <= numero <= MAX_NUMERO_ID:
        raise ValueError(f"numero must be between 1 and {MAX_NUMERO_ID}")
    return f"{prefijo}-{numero:0{DIGITOS_ID}d}"


class GeneradorIds:
    """Hands out consecutive IDs for one prefix: S-001, S-002, ...

    The counter only advances in tomar(), so callers can validate everything
    first and take the ID last, keeping failed operations side-effect free.
    """

    def __init__(self, prefijo):
        self._prefijo = prefijo
        self._siguiente = 1

    def hay_disponibles(self):
        """True while another ID fits in DIGITOS_ID digits."""
        return self._siguiente <= MAX_NUMERO_ID

    def ver_siguiente(self):
        """Return the next ID without consuming it."""
        return formatear_id(self._prefijo, self._siguiente)

    def tomar(self):
        """Consume and return the next ID. Raises ValueError when exhausted."""
        identificador = formatear_id(self._prefijo, self._siguiente)
        self._siguiente += 1
        return identificador
