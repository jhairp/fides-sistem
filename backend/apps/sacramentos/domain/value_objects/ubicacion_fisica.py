from dataclasses import dataclass


@dataclass(frozen=True)
class UbicacionFisica:
    """
    Value Object inmutable que representa la ubicación física de un documento en el archivo parroquial.
    Libro, folio y partida son texto: los libros históricos usan valores como '12-A' o 'S/N'.
    """
    numero_libro: str
    numero_folio: str
    numero_partida: str

    def __post_init__(self):
        for campo in ('numero_libro', 'numero_folio', 'numero_partida'):
            valor = str(getattr(self, campo) or '').strip()
            if not valor:
                raise ValueError("El número de libro, folio y partida son obligatorios.")
            object.__setattr__(self, campo, valor)

    def __str__(self) -> str:
        return f"Libro {self.numero_libro}, Folio {self.numero_folio}, Partida {self.numero_partida}"
