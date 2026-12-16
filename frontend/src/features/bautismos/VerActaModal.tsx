import React, { useEffect, useState } from 'react';
import type { NotaMarginal, PartidaBautismo } from '../../domain/types';
import { notasMarginalesService } from '../../services/notasMarginales';
import { fechaDMY, nombreDe } from '../partidas/utils';
import { ActaModal, type FilaActa } from '../partidas/ActaModal';

/** Acta de bautismo de solo lectura. */
export const VerActaModal: React.FC<{ bautismo: PartidaBautismo; onClose: () => void }> = ({ bautismo, onClose }) => {
  const [notas, setNotas] = useState<NotaMarginal[]>([]);
  useEffect(() => {
    notasMarginalesService.getNotas({ partida_bautismo: bautismo.partida }).then(setNotas).catch(() => setNotas([]));
  }, [bautismo.partida]);
  const p = bautismo.partida_detalle;
  const b = bautismo.bautizado_detalle;
  const filas: FilaActa[] = [
    ['Capilla', p?.capilla_nombre],
    ['Libro / Folio / Partida', p ? `${p.libro_numero} / ${p.numero_folio} / ${p.numero_partida}` : ''],
    ['Estado', p?.estado_partida],
    ['Bautizado', nombreDe(b)],
    ['CI / Sexo', [b?.ci, b?.sexo].filter(Boolean).join(' / ')],
    ['Fecha de bautismo', fechaDMY(p?.fecha_sacramento)],
    ['Fecha de nacimiento', fechaDMY(b?.fecha_nacimiento)],
    ['Lugar de nacimiento', b?.lugar_nacimiento],
    ['Padre', nombreDe(bautismo.padre_detalle)],
    ['Madre', nombreDe(bautismo.madre_detalle)],
    ['Padrino', nombreDe(bautismo.padrino_detalle)],
    ['Madrina', nombreDe(bautismo.madrina_detalle)],
    ['Registro civil (oficialía / libro / partida)',
      [b?.reg_civil_oficialia, b?.reg_civil_libro, b?.reg_civil_partida].filter(Boolean).join(' / ')],
    ['Sacerdote celebrante', p?.sacerdote_nombre],
    ['Sacerdote que certifica', p?.sacerdote_certificador_nombre],
    ['Hijo legítimo', bautismo.hijo_legitimo ? 'SÍ' : 'NO'],
    ['Notas marginales', p?.observaciones || (notas.length ? '' : 'NINGUNO.')],
    ...notas.map((n): FilaActa => [`Nota ${n.tipo_anotacion.replace('_', ' ')} (${fechaDMY(n.fecha_decreto)})`, n.descripcion]),
    ['Nota interna', p?.nota_interna],
  ];
  return <ActaModal titulo="ACTA DE BAUTISMO" filas={filas} onClose={onClose} />;
};
