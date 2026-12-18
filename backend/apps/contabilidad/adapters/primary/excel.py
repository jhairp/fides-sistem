"""
Exportación a Excel con el formato del libro diario del Santuario: una hoja por mes ('ENERO 2026'...), el libro
diario en A-F y el bloque 'CUENTAS MENSUALES' en H-K (ingresos generales, saldo mes anterior, egresos
administrativos y operativos, totales y saldo). Posiciones, anchos, celdas combinadas y estilos copiados del original.
"""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from apps.contabilidad.adapters.secondary.repositories import informe_mensual, movimientos_validos
from apps.contabilidad.domain.contabilidad import rango_mes

MESES = ('ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE',
         'NOVIEMBRE', 'DICIEMBRE')
ANCHOS = {'A': 10.33, 'B': 25.44, 'C': 17.66, 'D': 13.66, 'E': 11.44, 'F': 12.66, 'G': 8.88, 'H': 14, 'I': 8.44,
          'J': 33.66, 'K': 15.33}
FORMATO_BS = '_-* #,##0.00_-;\\-* #,##0.00_-;_-* "-"??_-;_-@_-'
FORMATO_FECHA = 'mm-dd-yy'
AZUL = '002060'

MEDIO, FINO = Side(style='medium'), Side(style='thin')
CAJA = Border(left=MEDIO, right=MEDIO, top=MEDIO, bottom=MEDIO)
CAJA_FINA = Border(left=FINO, right=FINO, top=FINO, bottom=FINO)
FILA = Border(left=MEDIO, right=MEDIO, top=FINO, bottom=FINO)
CENTRO = Alignment(horizontal='center', vertical='center', wrap_text=True)


def _fuente(negrita=False, tam=11, color=None, nombre='Arial'):
    return Font(name=nombre, size=tam, bold=negrita, color=color)


def _relleno(rgb):
    return PatternFill('solid', fgColor=rgb)


def _celda(ws, ref, valor=None, fuente=None, borde=None, alin=None, relleno=None, formato=None):
    c = ws[ref]
    c.value = valor
    c.font = fuente or _fuente()
    if borde:
        c.border = borde
    if alin:
        c.alignment = alin
    if relleno:
        c.fill = relleno
    if formato:
        c.number_format = formato
    return c


def _caja_combinada(ws, rango, borde):
    """Bordes en todas las celdas de un rango combinado (Excel solo dibuja los de cada celda)."""
    for fila in ws[rango]:
        for c in fila:
            c.border = borde


def _hoja(wb, anio, mes, movimientos, informe):
    nombre_mes = MESES[mes - 1]
    ws = wb.create_sheet(f'{nombre_mes} {anio}')
    ws.sheet_view.zoomScale = 80
    for col, ancho in ANCHOS.items():
        ws.column_dimensions[col].width = ancho

    # Títulos
    ws.merge_cells('A1:F2')
    _celda(ws, 'A1', f'LIBRO DIARIO "{nombre_mes}" {anio}', _fuente(True, 24, 'FFFFFF'), alin=CENTRO, relleno=_relleno('385723'))
    ws.merge_cells('H1:K2')
    _celda(ws, 'H1', f'CUENTAS MENSUALES {nombre_mes} {anio}', _fuente(True, 18, 'FFFFFF'), alin=CENTRO, relleno=_relleno(AZUL))
    ws.row_dimensions[3].height = 20.4

    # Libro diario (A-F)
    for col, titulo in zip('ABCDEF', ('FECHA', 'DETALLE', 'GLOSA', 'N° REC/FAC', 'INGRESO', 'GASTOS')):
        _celda(ws, f'{col}3', titulo, _fuente(True), CAJA, CENTRO)
    fila = 4
    for m in movimientos:
        valores = (m.fecha, m.detalle or m.cuenta.nombre, m.glosa, m.nro_comprobante,
                   m.monto if m.tipo == 'INGRESO' else None, m.monto if m.tipo == 'EGRESO' else None)
        for col, v in zip('ABCDEF', valores):
            _celda(ws, f'{col}{fila}', v, borde=FILA,
                   formato=FORMATO_FECHA if col == 'A' else FORMATO_BS if col in 'EF' else None)
        fila += 1

    # Cuentas mensuales (H-K)
    grupos = {g['grupo']: g for g in informe['grupos']}
    ingresos = grupos.get('INGRESOS_GENERALES', {'cuentas': []})['cuentas']
    ws.merge_cells('H3:K3')
    _celda(ws, 'H3', 'INGRESOS GENERALES', _fuente(True, 15, nombre='Calibri'), Border(bottom=Side(style='thick')), CENTRO)
    _encabezado_cuentas(ws, 5)
    r = 6
    for c in ingresos:
        _fila_cuenta(ws, r, c['codigo'], c['nombre'], c['total'])
        r += 1
    _fila_cuenta(ws, r, '', 'SALDO MES ANTERIOR', informe['saldo_anterior'], saldo=True)
    ws.merge_cells(f'H6:H{r}')
    _celda(ws, 'H6', 'INGRESOS', _fuente(True), alin=CENTRO)
    _caja_combinada(ws, f'H6:H{r}', CAJA)
    total_ingresos = informe['total_ingresos'] + informe['saldo_anterior']
    _total(ws, r + 1, 'TOTAL INGRESOS', total_ingresos)

    r += 3
    ws.merge_cells(f'H{r}:K{r}')
    _celda(ws, f'H{r}', 'EGRESOS GENERALES', _fuente(True, 15, nombre='Calibri'), Border(bottom=Side(style='thick')), CENTRO)
    ws.row_dimensions[r].height = 21
    r += 2
    _encabezado_cuentas(ws, r)
    r += 1
    for grupo, titulo in (('EGRESOS_ADMINISTRATIVOS', 'EGRESOS\nADMINISTRATIVOS'), ('EGRESOS_OPERATIVOS', 'EGRESOS\nOPERATIVOS')):
        cuentas = grupos.get(grupo, {'cuentas': []})['cuentas']
        if not cuentas:
            continue
        desde = r
        for c in cuentas:
            _fila_cuenta(ws, r, c['codigo'], c['nombre'], c['total'])
            r += 1
        ws.merge_cells(f'H{desde}:H{r - 1}')
        _celda(ws, f'H{desde}', titulo, _fuente(True), alin=CENTRO)
        _caja_combinada(ws, f'H{desde}:H{r - 1}', CAJA)
    _total(ws, r, 'TOTAL EGRESOS', informe['total_egresos'])

    # Resumen final: INGRESOS / EGRESOS (negativo) / SALDO
    r += 2
    verde = _relleno('C6E0B4')
    for i, (titulo, valor) in enumerate((('INGRESOS', total_ingresos), ('EGRESOS', -informe['total_egresos']),
                                         ('SALDO', informe['saldo']))):
        ws.merge_cells(f'I{r + i}:J{r + i}')
        _celda(ws, f'I{r + i}', titulo, _fuente(True), alin=CENTRO, relleno=verde)
        _caja_combinada(ws, f'I{r + i}:J{r + i}', CAJA_FINA)
        _celda(ws, f'K{r + i}', valor, _fuente(True), CAJA_FINA, relleno=verde, formato=FORMATO_BS)
    return ws


def _encabezado_cuentas(ws, r):
    for col, titulo in zip('IJK', ('CÓDIGO', 'DETALLE', 'MONTO Bs.')):
        _celda(ws, f'{col}{r}', titulo, _fuente(True), CAJA, CENTRO)


def _fila_cuenta(ws, r, codigo, nombre, monto, saldo=False):
    _celda(ws, f'I{r}', codigo, borde=FILA, alin=Alignment(horizontal='center'))
    _celda(ws, f'J{r}', nombre, _fuente(color=AZUL) if saldo else None, FILA,
           Alignment(horizontal='right') if saldo else None)
    _celda(ws, f'K{r}', monto, _fuente(saldo), FILA, relleno=_relleno('BDD7EE') if saldo else None, formato=FORMATO_BS)


def _total(ws, r, titulo, monto):
    azul = _relleno(AZUL)
    _celda(ws, f'J{r}', titulo, _fuente(True, color='FFFFFF'), CAJA, CENTRO, azul)
    _celda(ws, f'K{r}', monto, _fuente(True, color='FFFFFF'), CAJA, relleno=azul, formato=FORMATO_BS)


def libro_diario_xlsx(capilla_id, anio: int, meses) -> bytes:
    """Un .xlsx con una hoja por mes pedido (lista de 1..12) de la capilla."""
    wb = Workbook()
    wb.remove(wb.active)
    for mes in meses:
        inicio, fin = rango_mes(anio, mes)
        movimientos = list(movimientos_validos(capilla_id).filter(fecha__range=(inicio, fin))
                           .select_related('cuenta').order_by('fecha', 'created_at'))
        _hoja(wb, anio, mes, movimientos, informe_mensual(anio, mes, capilla_id))
    salida = BytesIO()
    wb.save(salida)
    return salida.getvalue()
