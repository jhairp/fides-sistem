import uuid
from django.db import models
from django.conf import settings
from django.core.serializers.json import DjangoJSONEncoder
from django.core.validators import MaxValueValidator, MinValueValidator

from apps.common.auditoria import AuditoriaManager
from apps.common.models import BaseModel
from apps.sacramentos.domain.ocupacion_libro import (
    MAX_PAGINAS, MAX_PARTIDAS_POR_PAGINA, PAGINAS_BASE, PARTIDAS_POR_PAGINA_BASE,
)


class ParroquiaModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=150)
    diocesis = models.CharField(max_length=150, default='ARQUIDIÓCESIS DE LA PAZ')
    telefono = models.CharField(max_length=30, blank=True, null=True)
    direccion = models.TextField(blank=True, null=True)
    estado = models.CharField(max_length=20, default='ACTIVA', choices=[('ACTIVA', 'Activa'), ('INACTIVA', 'Inactiva')])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AuditoriaManager()

    class Meta:
        db_table = 'parroquias'
        verbose_name = 'Parroquia'
        verbose_name_plural = 'Parroquias'

    def __str__(self):
        return self.nombre


class CapillaModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    # Vacía solo en capillas registradas con el nombre desde una partida (lugar de bautismo)
    parroquia = models.ForeignKey(ParroquiaModel, on_delete=models.RESTRICT, related_name='capillas',
                                  null=True, blank=True)
    nombre = models.CharField(max_length=150)
    telefono = models.CharField(max_length=30, blank=True, null=True)
    whatsapp = models.CharField(max_length=20, blank=True, null=True,
                                help_text='Número internacional sin + ni espacios, ej. 591XXXXXXXX')
    es_sede_principal = models.BooleanField(default=False)
    ciudad = models.CharField(max_length=100, default='LA PAZ')
    municipio = models.CharField(max_length=100, default='NUESTRA SEÑORA DE LA PAZ')
    direccion = models.TextField(blank=True, null=True)
    coordenadas_gps = models.CharField(max_length=100, blank=True, null=True)
    pais = models.CharField(max_length=60, default='BOLIVIA')
    provincia = models.CharField(max_length=100, blank=True, null=True)
    capacidad_personas = models.IntegerField(default=200)
    estado = models.CharField(max_length=20, default='ACTIVA', choices=[('ACTIVA', 'Activa'), ('INACTIVA', 'Inactiva')])
    legacy_source = models.CharField(max_length=80, blank=True, null=True)
    legacy_ref = models.CharField(max_length=80, blank=True, null=True)
    registro_minimo = models.BooleanField(
        default=False, db_default=False, help_text='Creada solo con el nombre desde una partida; faltan sus demás datos')
    # Plantilla de certificado por sacramento; vacío = la plantilla base de ese sacramento
    plantilla_bautismo = models.ForeignKey(
        'PlantillaCertificadoModel', on_delete=models.SET_NULL, null=True, blank=True, related_name='capillas_bautismo')
    plantilla_matrimonio = models.ForeignKey(
        'PlantillaCertificadoModel', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='capillas_matrimonio')
    plantilla_comunion = models.ForeignKey(
        'PlantillaCertificadoModel', on_delete=models.SET_NULL, null=True, blank=True, related_name='capillas_comunion')
    plantilla_confirmacion = models.ForeignKey(
        'PlantillaCertificadoModel', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='capillas_confirmacion')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AuditoriaManager()

    class Meta:
        db_table = 'capillas'
        verbose_name = 'Capilla'
        verbose_name_plural = 'Capillas'

    def __str__(self):
        return f"{self.nombre} ({self.parroquia.nombre})" if self.parroquia_id else self.nombre


class CapillaFotoModel(BaseModel):
    """
    Foto de una capilla para su tarjeta y la vista de feligreses. Se guarda en la base, ya reducida a JPEG
    (adapters/secondary/fotos.py), porque el disco del servidor de despliegue se borra en cada publicación.
    """
    capilla = models.ForeignKey(CapillaModel, on_delete=models.RESTRICT, related_name='fotos')
    imagen = models.BinaryField()
    estado = models.CharField(max_length=20, default='ACTIVA', choices=[('ACTIVA', 'Activa'), ('INACTIVA', 'Inactiva')])

    class Meta:
        db_table = 'fotos_capilla'
        verbose_name = 'Foto de Capilla'
        verbose_name_plural = 'Fotos de Capilla'
        ordering = ['created_at']

    def __str__(self):
        return f'Foto de {self.capilla.nombre}'


class PersonaModel(models.Model):
    TIPO_PERSONA_CHOICES = [
        ('FIEL', 'Fiel'),
        ('SACERDOTE', 'Sacerdote'),
        ('PADRE_MADRE', 'Padre/Madre'),
        ('PADRINO_MADRINA', 'Padrino/Madrina'),
        ('TESTIGO', 'Testigo'),
        ('HISTORICO', 'Histórico'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombres = models.CharField(max_length=100)
    apellido_paterno = models.CharField(max_length=100)
    apellido_materno = models.CharField(max_length=100, blank=True, null=True)
    ci = models.CharField(max_length=20, blank=True, null=True, help_text='Opcional para registros antiguos')
    fecha_nacimiento = models.DateField(blank=True, null=True)
    lugar_nacimiento = models.CharField(max_length=150, blank=True, null=True)
    sexo = models.CharField(max_length=1, choices=[('M', 'Masculino'), ('F', 'Femenino')], blank=True, null=True)
    estado_civil = models.CharField(max_length=30, default='SOLTERO')
    domicilio = models.TextField(blank=True, null=True)
    telefono = models.CharField(max_length=30, blank=True, null=True)
    reg_civil_oficialia = models.CharField(max_length=50, blank=True, null=True)
    reg_civil_libro = models.CharField(max_length=50, blank=True, null=True)
    reg_civil_partida = models.CharField(max_length=50, blank=True, null=True)
    tipo_persona = models.CharField(max_length=30, choices=TIPO_PERSONA_CHOICES, default='FIEL')
    estado = models.CharField(
        max_length=20, default='ACTIVO',
        choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo'), ('FALLECIDO', 'Fallecido')],
        help_text='Baja lógica: nunca se borra una persona',
    )
    legacy_source = models.CharField(max_length=80, blank=True, null=True)
    legacy_ref = models.CharField(max_length=80, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AuditoriaManager()

    class Meta:
        db_table = 'personas'
        verbose_name = 'Persona'
        verbose_name_plural = 'Personas'
        indexes = [
            models.Index(fields=['apellido_paterno', 'apellido_materno', 'nombres'], name='idx_personas_apellidos_nom'),
            models.Index(fields=['legacy_source', 'legacy_ref'], name='idx_personas_legacy_ref'),
        ]
        constraints = [
            models.UniqueConstraint(fields=['legacy_source', 'legacy_ref'], name='unique_persona_legacy_ref')
        ]

    def __str__(self):
        mat = f" {self.apellido_materno}" if self.apellido_materno else ""
        return f"{self.nombres} {self.apellido_paterno}{mat}"


class SacerdoteParroquiaModel(BaseModel):
    """Sacerdotes que celebran en las capillas de una parroquia: propios o invitados de otra."""
    persona = models.ForeignKey(PersonaModel, on_delete=models.PROTECT, related_name='parroquias_sacerdote')
    parroquia = models.ForeignKey(ParroquiaModel, on_delete=models.PROTECT, related_name='sacerdotes')
    vinculo = models.CharField(max_length=10, choices=[('PROPIO', 'Propio'), ('INVITADO', 'Invitado')])
    estado = models.CharField(max_length=20, default='ACTIVO', choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')])
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
                                       related_name='+', help_text='Vacío = enlazado según sus partidas')

    class Meta:
        db_table = 'sacerdotes_parroquia'
        verbose_name = 'Sacerdote de la parroquia'
        verbose_name_plural = 'Sacerdotes de la parroquia'
        constraints = [
            models.UniqueConstraint(fields=['persona', 'parroquia'], name='unique_sacerdote_parroquia'),
            models.UniqueConstraint(fields=['persona'], condition=models.Q(vinculo='PROPIO', estado='ACTIVO'),
                                    name='unique_sacerdote_propio_activo'),
        ]

    def __str__(self):
        return f"{self.persona} ({self.parroquia})"


class LibroSacramentalModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    capilla = models.ForeignKey(CapillaModel, on_delete=models.RESTRICT, related_name='libros')
    tipo_sacramento = models.CharField(
        max_length=20,
        choices=[('BAUTISMO', 'Bautismo'), ('COMUNION', 'Primera Comunión'), ('CONFIRMACION', 'Confirmación'), ('MATRIMONIO', 'Matrimonio')]
    )
    numero_libro = models.CharField(max_length=50)
    fecha_apertura = models.DateField()
    fecha_cierre = models.DateField(blank=True, null=True)
    estado = models.CharField(max_length=20, default='ABIERTO', choices=[('ABIERTO', 'Abierto'), ('CERRADO', 'Cerrado'), ('ARCHIVADO', 'Archivado')])
    # Capacidad: con ella se sabe qué lugares del libro faltan registrar (domain/ocupacion_libro.py)
    paginas = models.PositiveSmallIntegerField(
        default=PAGINAS_BASE, db_default=PAGINAS_BASE, validators=[MinValueValidator(1), MaxValueValidator(MAX_PAGINAS)],
        help_text='Páginas que tiene el libro físico')
    partidas_por_pagina = models.PositiveSmallIntegerField(
        default=PARTIDAS_POR_PAGINA_BASE, db_default=PARTIDAS_POR_PAGINA_BASE,
        validators=[MinValueValidator(1), MaxValueValidator(MAX_PARTIDAS_POR_PAGINA)], help_text='Partidas que entran en cada página')
    created_at = models.DateTimeField(auto_now_add=True)

    objects = AuditoriaManager()

    class Meta:
        db_table = 'libros_sacramentales'
        verbose_name = 'Libro Sacramental'
        verbose_name_plural = 'Libros Sacramentales'
        constraints = [
            models.UniqueConstraint(fields=['capilla', 'tipo_sacramento', 'numero_libro'], name='unique_libro_por_capilla')
        ]

    def __str__(self):
        return f"Libro N° {self.numero_libro} ({self.tipo_sacramento}) - {self.capilla.nombre}"


class PartidaBaseModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    libro = models.ForeignKey(LibroSacramentalModel, on_delete=models.RESTRICT, related_name='partidas')
    numero_folio = models.CharField(max_length=50, help_text='Página o folio físico del libro')
    numero_partida = models.CharField(max_length=50, help_text='Número de asiento o partida en el folio')
    fecha_sacramento = models.DateField()
    sacerdote_celebrante = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='sacramentos_celebrados', null=True, blank=True)
    sacerdote_certificador = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, related_name='sacramentos_certificados', null=True, blank=True)
    observaciones = models.TextField(blank=True, null=True)
    nota_interna = models.TextField(blank=True, null=True, help_text='Nota de uso interno; no se imprime en el certificado')
    imagen_escaneada_url = models.TextField(blank=True, null=True, help_text='URL de la foto o escaneo del libro histórico')
    estado_partida = models.CharField(max_length=20, default='ACTIVA', choices=[('ACTIVA', 'Activa'), ('RECTIFICADA', 'Rectificada'), ('ANULADA', 'Anulada')])
    registrado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='partidas_registradas')
    modificado_por = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='partidas_modificadas')
    legacy_source = models.CharField(max_length=80, blank=True, null=True)
    legacy_ref = models.CharField(max_length=80, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'partidas_base'
        verbose_name = 'Partida Base'
        verbose_name_plural = 'Partidas Base'
        constraints = [
            models.UniqueConstraint(fields=['libro', 'numero_folio', 'numero_partida'], name='unique_partida_fisica'),
            models.UniqueConstraint(fields=['legacy_source', 'legacy_ref'], name='unique_partida_legacy_ref'),
        ]

    def __str__(self):
        return f"Folio {self.numero_folio}, Partida {self.numero_partida} (Libro {self.libro.numero_libro})"


class PartidaBautismoModel(models.Model):
    partida = models.OneToOneField(PartidaBaseModel, primary_key=True, on_delete=models.CASCADE, related_name='bautismo')
    bautizado = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='bautismos_recibidos')
    padre = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='hijos_bautizados_padre')
    madre = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='hijos_bautizados_madre')
    padrino = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='ahijados_bautizo_padrino')
    madrina = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='ahijados_bautizo_madrina')
    hijo_legitimo = models.BooleanField(default=True)

    class Meta:
        db_table = 'partidas_bautismo'
        verbose_name = 'Partida de Bautismo'
        verbose_name_plural = 'Partidas de Bautismo'


class PartidaMatrimonioModel(models.Model):
    partida = models.OneToOneField(PartidaBaseModel, primary_key=True, on_delete=models.CASCADE, related_name='matrimonio')
    novio = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='matrimonios_novio')
    novia = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='matrimonios_novia')
    testigo_1 = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_testigo_1')
    testigo_2 = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_testigo_2')
    padrino = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_padrino')
    madrina = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_madrina')
    reg_civil_oficialia = models.CharField(max_length=50, blank=True, null=True)
    reg_civil_libro = models.CharField(max_length=50, blank=True, null=True)
    reg_civil_partida = models.CharField(max_length=50, blank=True, null=True)
    reg_civil_fecha = models.DateField(blank=True, null=True)
    reg_civil_lugar = models.CharField(max_length=150, blank=True, null=True)
    padre_novio = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_padre_novio')
    madre_novio = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_madre_novio')
    padre_novia = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_padre_novia')
    madre_novia = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='matrimonios_madre_novia')
    capilla_bautismo_novio = models.ForeignKey(CapillaModel, on_delete=models.SET_NULL, null=True, blank=True,
                                               related_name='bautizados_novios', help_text='Parroquia donde fue bautizado')
    capilla_bautismo_novia = models.ForeignKey(CapillaModel, on_delete=models.SET_NULL, null=True, blank=True,
                                               related_name='bautizadas_novias', help_text='Parroquia donde fue bautizada')

    class Meta:
        db_table = 'partidas_matrimonio'
        verbose_name = 'Partida de Matrimonio'
        verbose_name_plural = 'Partidas de Matrimonio'


class PartidaComunionModel(models.Model):
    partida = models.OneToOneField(PartidaBaseModel, primary_key=True, on_delete=models.CASCADE, related_name='comunion')
    comulgante = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='comuniones_recibidas')
    padre = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='hijos_comunion_padre')
    madre = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='hijos_comunion_madre')
    padrino = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='ahijados_comunion_padrino')
    madrina = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='ahijados_comunion_madrina')
    capilla_bautismo = models.ForeignKey(CapillaModel, on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='bautizados_comunion', help_text='Parroquia donde fue bautizado')

    class Meta:
        db_table = 'partidas_comunion'
        verbose_name = 'Partida de Primera Comunión'
        verbose_name_plural = 'Partidas de Primera Comunión'


class PartidaConfirmacionModel(models.Model):
    partida = models.OneToOneField(PartidaBaseModel, primary_key=True, on_delete=models.CASCADE, related_name='confirmacion')
    confirmado = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='confirmaciones_recibidas')
    padre = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='hijos_confirmacion_padre')
    madre = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='hijos_confirmacion_madre')
    padrino = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='ahijados_confirmacion_padrino')
    madrina = models.ForeignKey(PersonaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='ahijados_confirmacion_madrina')
    capilla_bautismo = models.ForeignKey(CapillaModel, on_delete=models.SET_NULL, null=True, blank=True,
                                         related_name='bautizados_confirmacion', help_text='Parroquia donde fue bautizado')

    class Meta:
        db_table = 'partidas_confirmacion'
        verbose_name = 'Partida de Confirmación'
        verbose_name_plural = 'Partidas de Confirmación'


class PlantillaCertificadoModel(models.Model):
    """
    Formato de impresión del certificado de un sacramento, diseñado como lienzo: `elementos`
    es la lista de textos, campos y líneas con su posición en mm (ver domain/plantillas_base.py).
    Cada capilla usa una por sacramento (CapillaModel.plantilla_<sacramento>); sin asignar usa
    la base de ese sacramento (es_base=True, una por sacramento).
    """
    TIPOS = [('BAUTISMO', 'Bautismo'), ('MATRIMONIO', 'Matrimonio'), ('COMUNION', 'Primera Comunión'),
             ('CONFIRMACION', 'Confirmación')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    nombre = models.CharField(max_length=100, unique=True)
    descripcion = models.TextField(blank=True, null=True)
    tipo_sacramento = models.CharField(max_length=20, choices=TIPOS, default='BAUTISMO')
    es_base = models.BooleanField(default=False, help_text='Plantilla por defecto del sacramento; no se edita ni se da de baja')
    elementos = models.JSONField(default=list, blank=True)
    presbitero_suscrito = models.CharField(max_length=150, blank=True, null=True,
                                           help_text='Nombre en "El suscrito presbítero"; vacío = sacerdote que certifica')
    estado = models.CharField(max_length=20, default='ACTIVA', choices=[('ACTIVA', 'Activa'), ('INACTIVA', 'Inactiva')])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AuditoriaManager()

    class Meta:
        db_table = 'plantillas_certificado'
        verbose_name = 'Plantilla de Certificado'
        verbose_name_plural = 'Plantillas de Certificado'

    def __str__(self):
        return self.nombre


class PrecioCertificadoModel(models.Model):
    """
    Precio en Bs del certificado de cada sacramento en una capilla. Al imprimir un certificado se cobra
    este precio y su ingreso se registra en contabilidad con la cuenta indicada. Sin borrado físico: INACTIVO.
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    capilla = models.ForeignKey(CapillaModel, on_delete=models.RESTRICT, related_name='precios_certificado')
    tipo_sacramento = models.CharField(max_length=20, choices=PlantillaCertificadoModel.TIPOS)
    precio = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Bs; 0 = certificado gratuito')
    cuenta_contable = models.ForeignKey('contabilidad.CuentaContableModel', on_delete=models.SET_NULL, null=True, blank=True,
                                        related_name='precios_certificado', help_text='Cuenta de ingreso; vacía = 1.1.14 Donación')
    estado = models.CharField(max_length=20, default='ACTIVO', choices=[('ACTIVO', 'Activo'), ('INACTIVO', 'Inactivo')])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AuditoriaManager()

    class Meta:
        db_table = 'precios_certificado'
        verbose_name = 'Precio de Certificado'
        verbose_name_plural = 'Precios de Certificados'
        ordering = ['capilla__nombre', 'tipo_sacramento']
        constraints = [
            models.UniqueConstraint(fields=['capilla', 'tipo_sacramento'], name='uq_precio_certificado_capilla_tipo'),
            models.CheckConstraint(condition=models.Q(precio__gte=0), name='ck_precio_certificado_no_negativo'),
        ]

    def __str__(self):
        return f'{self.capilla} · {self.tipo_sacramento} · {self.precio} Bs'


class ImpresionCertificadoModel(models.Model):
    """Registro inmutable de cada certificado impreso y el número del papel membretado usado."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partida = models.ForeignKey(PartidaBaseModel, on_delete=models.RESTRICT, related_name='impresiones')
    numero_papel = models.CharField(max_length=30, unique=True, help_text='Nº impreso en la hoja membretada')
    plantilla = models.ForeignKey(PlantillaCertificadoModel, on_delete=models.SET_NULL, null=True, blank=True,
                                  related_name='impresiones')
    numero_recibo = models.CharField(max_length=30, blank=True, default='', help_text='Nº del recibo con que se cobró el certificado')
    monto = models.DecimalField(max_digits=10, decimal_places=2, default=0,
                                help_text='Precio cobrado en Bs (tabla de precios de la capilla al imprimir)')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='certificados_impresos')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'impresiones_certificado'
        verbose_name = 'Impresión de Certificado'
        verbose_name_plural = 'Impresiones de Certificados'


class NotaMarginalModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partida_bautismo = models.ForeignKey(PartidaBautismoModel, on_delete=models.RESTRICT, related_name='notas_marginales', null=True, blank=True, help_text='Opcional si se anota sobre un bautismo externo')
    tipo_anotacion = models.CharField(
        max_length=30,
        choices=[('MATRIMONIO', 'Matrimonio'), ('CONFIRMACION', 'Confirmación'), ('ORDEN_SACERDOTAL', 'Orden Sacerdotal'), ('RECTIFICACION', 'Rectificación'), ('NULIDAD', 'Nulidad')]
    )
    partida_origen = models.ForeignKey(PartidaBaseModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='notas_marginales_generadas')
    descripcion = models.TextField()
    fecha_decreto = models.DateField()
    autorizado_por = models.ForeignKey(PersonaModel, on_delete=models.RESTRICT, related_name='notas_marginales_autorizadas')
    parroquia_externa_nombre = models.CharField(max_length=150, blank=True, null=True, help_text='Si el bautismo fue realizado en otra parroquia externa')
    ciudad_externa = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'notas_marginales'
        verbose_name = 'Nota Marginal'
        verbose_name_plural = 'Notas Marginales'


class AuditoriaPartidaModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    partida = models.ForeignKey(PartidaBaseModel, on_delete=models.CASCADE, related_name='auditorias')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT)
    accion = models.CharField(max_length=20, choices=[('CREACION', 'Creación'), ('MODIFICACION', 'Modificación'), ('RECTIFICACION', 'Rectificación'), ('ANULACION', 'Anulación'),
                                                        ('IMPRESION', 'Impresión de certificado')])
    datos_anteriores = models.JSONField(blank=True, null=True)
    datos_nuevos = models.JSONField(blank=True, null=True)
    motivo_justificacion = models.TextField(blank=True, null=True)
    tipo_motivo = models.CharField(max_length=30, blank=True, null=True, choices=[
        ('ERROR_DIGITACION', 'Datos incorrectos al subirlo al sistema'),
        ('CORRECCION_ARZOBISPADO', 'Datos corregidos del libro con permiso del Arzobispado'),
        ('ACTUALIZACION', 'Actualización (datos registrados recientemente)'),
    ], help_text='Motivo obligatorio de cada edición')
    ip_origen = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'auditoria_partidas'
        verbose_name = 'Auditoría de Partida'
        verbose_name_plural = 'Auditorías de Partidas'


class AuditoriaCambioModel(models.Model):
    """
    Cambios de todo lo que no es una partida (las partidas van a `auditoria_partidas`): quién creó, editó o dio de
    baja qué registro, con los valores de antes y después. Las filas las escribe apps/common/auditoria.py.
    """
    ACCIONES = [('CREACION', 'Creación'), ('MODIFICACION', 'Modificación'), ('ACTIVACION', 'Activación'),
                ('DESACTIVACION', 'Desactivación'), ('ANULACION', 'Anulación'), ('ELIMINACION', 'Eliminación')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tabla = models.CharField(max_length=60, help_text='db_table del registro cambiado')
    registro_id = models.CharField(max_length=40)
    registro = models.CharField(max_length=250, help_text='Nombre del registro al momento del cambio')
    capilla = models.ForeignKey(CapillaModel, on_delete=models.SET_NULL, null=True, blank=True, related_name='+',
                                help_text='Vacía = el registro no pertenece a una capilla')
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name='+',
                                help_text='Vacío = registro público de un feligrés')
    accion = models.CharField(max_length=20, choices=ACCIONES)
    datos_anteriores = models.JSONField(blank=True, null=True, encoder=DjangoJSONEncoder)
    datos_nuevos = models.JSONField(blank=True, null=True, encoder=DjangoJSONEncoder)
    ip_origen = models.GenericIPAddressField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = 'auditoria_cambios'
        verbose_name = 'Auditoría de Cambio'
        verbose_name_plural = 'Auditoría de Cambios'
