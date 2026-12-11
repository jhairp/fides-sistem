class SacramentoError(Exception):
    """Base de las excepciones de negocio del módulo sacramentos."""


class DatosInvalidosError(SacramentoError):
    """Datos que violan una regla de negocio (HTTP 400)."""


class PartidaDuplicadaError(DatosInvalidosError):
    """Ya existe una partida en el mismo libro, folio y número (HTTP 400)."""


class PartidaAnuladaError(DatosInvalidosError):
    """Operación no permitida sobre una partida ANULADA (HTTP 400)."""


class SinJurisdiccionError(SacramentoError):
    """El usuario no tiene jurisdicción sobre la capilla del libro (HTTP 403)."""


class NoEncontradoError(SacramentoError):
    """Recurso inexistente (HTTP 404)."""
