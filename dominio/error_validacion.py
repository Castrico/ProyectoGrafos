"""Validation error reported by the scenario loader (task D1, docs/CONTRATO_JSON.md section 8)."""

from dataclasses import dataclass

# Validation phase of every error code (contract 8.2). Errors are shown sorted by phase.
FASE_ERROR = {
    # Phase 1 - reading (stops validation)
    "ARCHIVO_ILEGIBLE": 1,
    "CODIFICACION_INVALIDA": 1,
    "JSON_MAL_FORMADO": 1,
    "CLAVE_DUPLICADA": 1,
    "RAIZ_NO_OBJETO": 1,
    "VERSION_NO_SOPORTADA": 1,
    # Phase 2 - structure and types
    "CAMPO_FALTANTE": 2,
    "TIPO_INVALIDO": 2,
    "NUMERO_NO_FINITO": 2,
    "ID_VACIO": 2,
    "TIPO_POSICION_INVALIDO": 2,
    "CAMPO_NO_PERMITIDO": 2,
    # Phase 3 - values
    "COORDENADA_NO_POSITIVA_GE": 3,
    "TIEMPO_NO_POSITIVO": 3,
    "ARISTA_SIN_MEDIO": 3,
    "RESISTENCIA_INVALIDA": 3,
    "PUENTE_INCOMPLETO": 3,
    "PERSONAS_RECONSTRUCCION_INVALIDAS": 3,
    "CANDIDATO_INCOMPLETO": 3,
    "RADIO_VIGILANCIA_NO_POSITIVO": 3,
    "ALTURA_NEGATIVA": 3,
    "LONGITUD_NO_POSITIVA": 3,
    "VELOCIDAD_NO_POSITIVA": 3,
    "K_NO_POSITIVO": 3,
    "D0_NO_POSITIVO": 3,
    "ALFA_NEGATIVO": 3,
    "BETA_NEGATIVO": 3,
    "PASO_COMBATE_NO_POSITIVO": 3,
    "PASO_COMBATE_MAYOR_A_1": 3,
    "PRESUPUESTO_NEGATIVO": 3,
    "COSTO_HELICOPTERO_INVALIDO": 3,
    "USOS_HELICOPTERO_INVALIDOS": 3,
    "CANTIDAD_CONVOY_INVALIDA": 3,
    "CONVOY_VACIO": 3,
    # Phase 4 - identity and references
    "ID_DUPLICADO": 4,
    "ARISTA_VERTICE_INEXISTENTE": 4,
    "ARISTA_LAZO": 4,
    "ENTRADA_SALIDA_INEXISTENTE": 4,
    # Phase 5 - global rules
    "SIN_BASE": 5,
    "VARIAS_BASES": 5,
    "ENTRADA_IGUAL_SALIDA": 5,
    "SIN_CAMINO_ENTRADA_SALIDA": 5,
}


@dataclass(frozen=True)
class ErrorValidacion:
    """One problem found in a scenario file.

    codigo  -- stable code from the contract (e.g. ARISTA_VERTICE_INEXISTENTE), used by tests.
    ruta    -- location inside the JSON (e.g. grafo_elevado.aristas[3].v); empty for file errors.
    mensaje -- Spanish explanation shown to the user.
    """

    codigo: str
    ruta: str
    mensaje: str

    @property
    def fase(self):
        return FASE_ERROR[self.codigo]

    def __str__(self):
        return f"{self.ruta}: {self.mensaje}" if self.ruta else self.mensaje
