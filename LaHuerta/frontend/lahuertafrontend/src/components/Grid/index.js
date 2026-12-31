import React from 'react';
import Box from '@mui/material/Box';
import Tooltip from '@mui/material/Tooltip';
import { DataGrid } from '@mui/x-data-grid';
import useMediaQuery from '@mui/material/useMediaQuery';
import SearchIcon from '@mui/icons-material/Search';
import EditIcon from '@mui/icons-material/EditOutlined';
import DeleteIcon from '@mui/icons-material/DeleteOutline';
import RoundedCheckbox from '../RoundedCheckbox';

/**
 * DataGridDemo — grilla reutilizable.
 *
 * Props:
 *   rows              — array de filas (cada fila debe tener `id`)
 *   columns           — definición de columnas MUI DataGrid:
 *                         { field, headerName, flex?, width?, minWidth?, renderCell? }
 *                         Si una columna no tiene `flex` ni `width`, se le calcula
 *                         minWidth en base al header vs. el contenido más largo.
 *                         hiddenOnMobile: true la oculta en mobile; mobileOnly: true la muestra solo en mobile
 *                         (ej. una columna que resume varias de desktop). mobileFlex: su ancho relativo en mobile
 *                         (default 1, igual para todas).
 *                         truncateAtMaxChars: true corta el texto en MAX_CONTENT_CHARS caracteres con "…",
 *                         en web y en mobile, y lo muestra completo en el tooltip (ej. nombres de clientes).
 *                         tooltip: (row) => string — tooltip propio de la celda, aunque el texto no esté cortado
 *                         (ej. la fecha y hora exacta de "hace 3 horas"). Igual que el del texto cortado: al pasar
 *                         el mouse o manteniendo apretado en mobile.
 *   onEdit            — (id) => void
 *   onDelete          — (id) => void
 *   onDetail          — (id) => void  (opcional — omitir para ocultar el botón)
 *   onSelectionChange — (ids[]) => void
 *   multiSelect       — bool (default true) — activa checkboxes y selección múltiple
 *   pageSize          — number (default 10)
 *   pageSizeOptions   — number[] (default [10, 25, 50]) — opciones del selector "Rows per page"
 *   groupActions      — boolean (default false): Detalle, Editar y Eliminar en una sola columna "Acción"
 *   canEdit / canDelete — (row) => bool: si devuelve false, el botón se muestra grisado y sin acción
 *                         (no desaparece, así los íconos quedan alineados entre filas)
 *   editDisabledReason / deleteDisabledReason — string o (row) => string: tooltip del botón grisado
 *                         (default 'No se puede editar' / 'No se puede eliminar')
 *   deleteLabel       — texto del botón de borrar (tooltip y encabezado; default 'Eliminar'). Ej. 'Anular'
 *                         en pantallas con borrado lógico.
 *   deleteIcon        — ícono del botón de borrar (default el tacho)
 *   extraActions      — acciones propias de la pantalla, como íconos después de Detalle (con groupActions):
 *                         [{ key, label, icon, onClick: (row) => void, isEnabled?: (row) => bool,
 *                            disabledReason?: string | (row) => string, danger?: bool,
 *                            needsAttention?: (row) => bool, attentionReason?: string }]
 *                         Igual que Editar y Eliminar: si isEnabled devuelve false, el ícono queda grisado
 *                         con el motivo en el tooltip. danger: se tiñe de rojo al pasar el mouse.
 *                         needsAttention: si devuelve true, el ícono titila (clase action-attention) para
 *                         marcar que esa acción está pendiente; attentionReason se suma al tooltip.
 *                         attentionTone: 'attention' (ámbar, default) | 'success' (verde), el color del
 *                         estado al que lleva la acción (ej. Cobrar → Cobrado).
 *                         dataTour: data-tour del botón, para que un tutorial lo resalte en la fila
 *                         (como grid-detail). Grisado no lleva data-tour, igual que Editar y Eliminar.
 *   getRowClassName   — (params) => string — para resaltar filas (ej. devolver 'row-highlighted'
 *                         cuando la fila tiene cambios sin guardar)
 */

// Calcula el minWidth de cada columna comparando el largo del headerName
// contra el contenido más largo. El mayor determina el mínimo.
// Se aplica a todas las columnas sin ancho fijo (width), tanto si tienen flex
// explícito como si no, para evitar que se achiquen por debajo del texto.
// En mobile el contenido no cuenta: un texto largo (ej. un nombre extenso) inflaría la
// columna y generaría scroll horizontal. Ahí las columnas se reparten el ancho de la
// pantalla y la celda corta el texto con "…".
// En desktop el contenido cuenta hasta MAX_CONTENT_CHARS: más allá de eso la celda corta
// con "…" (y muestra el texto completo en un tooltip) en vez de ensanchar la columna.
const MAX_CONTENT_CHARS = 28;

function calculateColumnWidths(rows, columns, isMobile = false) {
  const contentCharWidth = isMobile ? 7 : 9;
  const headerCharWidth = 9; // headers siempre en uppercase con letter-spacing
  const padding = isMobile ? 8 : 24;

  return columns.map((column) => {
    // Columnas con ancho fijo: no tocar
    if (column.width != null) return column;

    const titleLength = column.headerName ? column.headerName.length : 0;
    const contentLengths = rows.length
      ? rows.map((row) => (row[column.field] != null ? String(row[column.field]).length : 0))
      : [0];
    const maxContentLength = isMobile ? 0 : Math.min(Math.max(...contentLengths), MAX_CONTENT_CHARS);
    const minWidthFloor = column.minWidth || (isMobile ? 60 : 80);
    const minWidth = Math.max(
      titleLength * headerCharWidth + padding,
      maxContentLength * contentCharWidth + padding,
      minWidthFloor
    );

    if (column.flex != null) {
      return { ...column, minWidth };
    }

    return { ...column, minWidth, flex: isMobile ? 1 : minWidth };
  });
}

// Celda de texto que corta con "…" y, solo si el texto quedó cortado, muestra el
// contenido completo en un tooltip: al pasar el mouse en desktop, o manteniendo apretado
// en mobile. En mobile el toque corto sigue abriendo el detalle; el toque largo que abrió
// el tooltip no lo abre.
// maxChars: además del corte por ancho, corta el texto en esa cantidad de caracteres (igual en web y en mobile).
// tooltip: texto propio del tooltip; si viene, se muestra siempre en vez del texto completo.
function TruncatedCell({ value, align = 'left', maxChars, tooltip }) {
  const [isTruncated, setIsTruncated] = React.useState(false);
  const isTouchingRef = React.useRef(false);
  const openedByLongPressRef = React.useRef(false);
  const text = value == null ? '' : String(value);
  const cutByChars = maxChars != null && text.length > maxChars;
  const shownText = cutByChars ? `${text.slice(0, maxChars).trimEnd()}…` : text;

  const checkTruncated = (e) => setIsTruncated(e.currentTarget.scrollWidth > e.currentTarget.clientWidth);

  return (
    <Tooltip
      title={tooltip || (isTruncated || cutByChars ? text : '')}
      placement="top"
      arrow
      enterTouchDelay={600}
      onOpen={() => {
        if (isTouchingRef.current) openedByLongPressRef.current = true;
      }}
    >
      <span
        onMouseEnter={checkTruncated}
        onTouchStart={(e) => {
          isTouchingRef.current = true;
          openedByLongPressRef.current = false;
          checkTruncated(e);
        }}
        onTouchEnd={() => {
          isTouchingRef.current = false;
        }}
        onContextMenu={(e) => {
          if (isTouchingRef.current) e.preventDefault();
        }}
        onClick={(e) => {
          if (openedByLongPressRef.current) {
            openedByLongPressRef.current = false;
            e.stopPropagation();
          }
        }}
        style={{ display: 'block', width: '100%', textAlign: align, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', WebkitTouchCallout: 'none' }}
      >
        {shownText}
      </span>
    </Tooltip>
  );
}

// Las columnas sin renderCell propio usan TruncatedCell.
const withTruncatedCells = (columns) =>
  columns.map((column) => (column.renderCell ? column : {
    ...column,
    renderCell: (params) => (
      <TruncatedCell
        value={params.formattedValue ?? params.value}
        align={column.align}
        maxChars={column.truncateAtMaxChars ? MAX_CONTENT_CHARS : undefined}
        tooltip={column.tooltip ? column.tooltip(params.row) : undefined}
      />
    ),
  }));

// Botón redondo de 32px de la columna "Acción" agrupada (mismo diseño que DEV-142).
const roundActionButtonSx = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  width: '32px',
  height: '32px',
  borderRadius: '50%',
  border: 'none',
  background: 'none',
  cursor: 'pointer',
  color: 'var(--color-on-surface-muted)',
  transition: 'all 0.15s',
};

const actionButtonSx = {
  display: 'inline-flex',
  alignItems: 'center',
  justifyContent: 'center',
  padding: '6px',
  borderRadius: '8px',
  border: 'none',
  background: 'none',
  cursor: 'pointer',
  color: 'var(--color-on-surface-muted)',
  transition: 'all 0.15s',
};

export default function DataGridDemo({
  rows,
  columns,
  onSelectionChange,
  onDelete,
  onEdit,
  onDetail,
  canDelete,
  canEdit,
  editDisabledReason = 'No se puede editar',
  deleteDisabledReason = 'No se puede eliminar',
  deleteLabel = 'Eliminar',
  deleteIcon: DeleteActionIcon = DeleteIcon,
  extraActions = [],
  isRowSelectable,
  showEdit = true,
  showDelete = true,
  groupActions = false,
  multiSelect = true,
  pageSize = 10,
  pageSizeOptions = [10, 25, 50],
  getRowClassName,
}) {
  const isMobile = useMediaQuery('(max-width:600px)');
  const columnVisibilityModel = {};
  const actionColWidth = isMobile ? 48 : 120;

  const renderDetailButton = (params, buttonSx = actionButtonSx) => (
    <Tooltip title="Ver detalle">
      <button
        style={buttonSx}
        onMouseEnter={e => { e.currentTarget.style.color = '#4a7bc4'; e.currentTarget.style.background = 'rgba(93,137,200,0.08)'; }}
        onMouseLeave={e => { e.currentTarget.style.color = 'var(--color-on-surface-muted)'; e.currentTarget.style.background = 'none'; }}
        onClick={() => onDetail(params.row.id)}
        data-tour="grid-detail"
        data-tour-row={params.row.id}
      >
        <SearchIcon sx={{ fontSize: 18 }} />
      </button>
    </Tooltip>
  );

  // Acción no permitida en la fila: el botón queda en su lugar, grisado y sin acción, con el motivo
  // en el tooltip. Sin data-tour: los pasos del tutorial no apuntan a un botón que no se puede usar.
  const renderDisabledButton = (Icon, reason, row, buttonSx) => (
    <Tooltip title={typeof reason === 'function' ? reason(row) : reason}>
      <span style={{ display: 'inline-flex' }}>
        <button
          type="button"
          disabled
          aria-disabled="true"
          style={{ ...buttonSx, cursor: 'not-allowed', color: 'var(--color-border-subtle)' }}
        >
          <Icon sx={{ fontSize: 18 }} />
        </button>
      </span>
    </Tooltip>
  );

  const renderEditButton = (params, buttonSx = actionButtonSx) => {
    if (canEdit && !canEdit(params.row)) return renderDisabledButton(EditIcon, editDisabledReason, params.row, buttonSx);
    return (
      <Tooltip title="Editar">
        <button
          style={buttonSx}
          onMouseEnter={e => { e.currentTarget.style.color = '#4a7bc4'; e.currentTarget.style.background = 'rgba(93,137,200,0.08)'; }}
          onMouseLeave={e => { e.currentTarget.style.color = 'var(--color-on-surface-muted)'; e.currentTarget.style.background = 'none'; }}
          onClick={() => onEdit(params.row.id)}
          data-tour="grid-edit"
          data-tour-row={params.row.id}
        >
          <EditIcon sx={{ fontSize: 18 }} />
        </button>
      </Tooltip>
    );
  };

  const renderDeleteButton = (params, buttonSx = actionButtonSx) => {
    if (canDelete && !canDelete(params.row)) return renderDisabledButton(DeleteActionIcon, deleteDisabledReason, params.row, buttonSx);
    return (
      <Tooltip title={deleteLabel}>
        <button
          style={buttonSx}
          onMouseEnter={e => { e.currentTarget.style.color = '#ef4444'; e.currentTarget.style.background = 'rgba(239,68,68,0.06)'; }}
          onMouseLeave={e => { e.currentTarget.style.color = 'var(--color-on-surface-muted)'; e.currentTarget.style.background = 'none'; }}
          onClick={() => onDelete(params.row.id)}
          data-tour="grid-delete"
          data-tour-row={params.row.id}
        >
          <DeleteActionIcon sx={{ fontSize: 18 }} />
        </button>
      </Tooltip>
    );
  };

  const renderExtraAction = (action) => (params, buttonSx = actionButtonSx) => {
    const {
      label, icon: ActionIcon, onClick, isEnabled, disabledReason = `No se puede ${label.toLowerCase()}`, danger,
      needsAttention, attentionReason, attentionTone, dataTour,
    } = action;
    if (isEnabled && !isEnabled(params.row)) return renderDisabledButton(ActionIcon, disabledReason, params.row, buttonSx);
    const hover = danger ? { color: '#ef4444', background: 'rgba(239,68,68,0.06)' } : { color: '#4a7bc4', background: 'rgba(93,137,200,0.08)' };
    const attention = Boolean(needsAttention && needsAttention(params.row));
    const title = attention && attentionReason ? `${label}: ${attentionReason}` : label;
    return (
      <Tooltip title={title}>
        <button
          type="button"
          aria-label={title}
          data-tour={dataTour}
          data-tour-row={dataTour ? params.row.id : undefined}
          className={attention ? `action-attention${attentionTone === 'success' ? ' action-attention-success' : ''}` : undefined}
          style={buttonSx}
          onMouseEnter={e => { e.currentTarget.style.color = hover.color; e.currentTarget.style.background = hover.background; }}
          onMouseLeave={e => { e.currentTarget.style.color = 'var(--color-on-surface-muted)'; e.currentTarget.style.background = 'none'; }}
          onClick={() => onClick(params.row)}
        >
          <ActionIcon sx={{ fontSize: 18 }} />
        </button>
      </Tooltip>
    );
  };

  const actionColumnBase = { width: actionColWidth, sortable: false, headerAlign: 'center', align: 'center' };

  const detailColumn = onDetail
    ? { ...actionColumnBase, field: 'detail', headerName: 'Detalle', renderCell: (params) => renderDetailButton(params) }
    : null;

  const editColumn = { ...actionColumnBase, field: 'edit', headerName: 'Editar', renderCell: (params) => renderEditButton(params) };

  const deleteColumn = { ...actionColumnBase, field: 'delete', headerName: deleteLabel, renderCell: (params) => renderDeleteButton(params) };

  // groupActions: Detalle, Editar y Eliminar juntos en una sola columna "Acción" (mismos botones y data-tour).
  const actionRenderers = [
    onDetail ? renderDetailButton : null,
    ...extraActions.map(renderExtraAction),
    showEdit ? renderEditButton : null,
    showDelete ? renderDeleteButton : null,
  ].filter(Boolean);
  const groupedActionsColumn = actionRenderers.length
    ? {
        ...actionColumnBase,
        field: 'actions',
        headerName: 'Acción',
        width: 48 + actionRenderers.length * 36,
        renderCell: (params) => (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4, height: '100%' }}>
            {actionRenderers.map((render, index) => <React.Fragment key={index}>{render(params, roundActionButtonSx)}</React.Fragment>)}
          </div>
        ),
      }
    : null;

  const processedColumns = isMobile
    ? columns
        .filter(col => !col.hiddenOnMobile)
        .map(col => {
          const base = col.mobileHeaderName
            ? { ...col, headerName: col.mobileHeaderName, sortable: false }
            : { ...col, sortable: false };
          return { ...base, flex: col.mobileFlex || 1, minWidth: undefined };
        })
    : columns.filter(col => !col.mobileOnly);

  const actionColumns = isMobile ? [] : (groupActions ? [groupedActionsColumn] : [
    detailColumn,
    showEdit ? editColumn : null,
    showDelete ? deleteColumn : null,
  ]).filter(Boolean);
  const adjustedColumns = withTruncatedCells(calculateColumnWidths(rows, processedColumns, isMobile)).concat(actionColumns);

  return (
    <Box sx={{ width: '100%' }}>
      <DataGrid
        rows={rows}
        columns={adjustedColumns}
        initialState={{
          pagination: { paginationModel: { pageSize } },
        }}
        pageSizeOptions={pageSizeOptions}
        columnVisibilityModel={columnVisibilityModel}
        checkboxSelection={multiSelect && !isMobile}
        isRowSelectable={isRowSelectable ? (params) => isRowSelectable(params.row) : undefined}
        onRowSelectionModelChange={(sel) => onSelectionChange?.(sel)}
        onRowClick={isMobile && onDetail ? (params) => onDetail(params.row.id) : undefined}
        getRowClassName={getRowClassName}
        disableRowSelectionOnClick
        disableColumnMenu
        autoHeight
        slots={{ baseCheckbox: RoundedCheckbox }}
        // Para los tutoriales: cada fila ya trae su id en data-id (DataGrid).
        slotProps={{ row: { 'data-tour': 'grid-row' } }}
        sx={{
          width: '100%',
          border: 'none',
          fontFamily: 'Inter, sans-serif',
          fontSize: '0.875rem',

          // ── Headers ────────────────────────────────────────────
          // El !important es necesario: MUI-X DataGrid pinta el fondo del header con una
          // capa interna propia (ligada a theme.palette.background.paper) por encima del
          // background-color que le pasamos acá, "lavando" nuestro color si no se fuerza.
          '& .MuiDataGrid-columnHeaders': {
            backgroundColor: 'var(--color-surface-low) !important',
            borderBottom: '1px solid var(--color-border-subtle)',
            borderRadius: 0,
          },
          '& .MuiDataGrid-columnHeader': {
            backgroundColor: 'var(--color-surface-low) !important',
            padding: '0 12px',
            '&:focus, &:focus-within': { outline: 'none' },
          },
          '& .MuiDataGrid-columnHeaderCheckbox': {
            padding: 0,
          },
          '& .MuiDataGrid-columnHeaderTitle': {
            fontSize: '0.6875rem',
            fontWeight: 700,
            textTransform: 'uppercase',
            letterSpacing: '0.05em',
            color: 'var(--color-on-surface-muted)',
          },
          '& .MuiDataGrid-columnSeparator': { display: 'none' },

          // ── Filas ──────────────────────────────────────────────
          '& .MuiDataGrid-row': {
            cursor: isMobile && onDetail ? 'pointer' : 'default',
            '&:hover': { backgroundColor: 'var(--color-surface-low)' },
            '&.Mui-selected': {
              backgroundColor: 'rgba(93,137,200,0.05)',
              '&:hover': { backgroundColor: 'rgba(93,137,200,0.08)' },
            },
          },
          // Fila resaltada (ej. con cambios sin guardar) — pasar 'row-highlighted' vía getRowClassName.
          // Usa --color-row-highlight-rgb, que define un tono más oscuro en claro y uno más
          // claro en oscuro (ver index.css), para que el contraste se note en ambos temas.
          '& .MuiDataGrid-row.row-highlighted': {
            backgroundColor: 'rgb(var(--color-row-highlight-rgb) / 0.16)',
            '&:hover': { backgroundColor: 'rgb(var(--color-row-highlight-rgb) / 0.26)' },
          },
          // Fila de usuario pendiente de aprobación — pasar 'row-pending-approval' vía getRowClassName.
          // Mismo nivel de opacidad que row-highlighted (0.16/0.26) más un borde
          // izquierdo sólido, para que se distinga también en el tema claro.
          '& .MuiDataGrid-row.row-pending-approval': {
            backgroundColor: 'rgb(var(--color-row-pending-rgb) / 0.16)',
            borderLeft: '3px solid var(--color-row-pending)',
            '&:hover': { backgroundColor: 'rgb(var(--color-row-pending-rgb) / 0.26)' },
          },
          '& .MuiDataGrid-cell': {
            padding: '0 12px',
            color: 'var(--color-on-surface)',
            borderBottom: '1px solid var(--color-border-subtle)',
            '&:focus, &:focus-within': { outline: 'none' },
          },
          '& .MuiDataGrid-cell--textCenter': {
            justifyContent: 'center !important',
          },
          '& .MuiDataGrid-cell--textCenter .MuiDataGrid-cellContent': {
            textAlign: 'center',
            width: '100%',
          },

          // ── Checkbox ───────────────────────────────────────────
          '& .MuiCheckbox-root': {
            '&:hover': { backgroundColor: 'rgba(93,137,200,0.06)' },
          },

          // ── Paginación ─────────────────────────────────────────
          '& .MuiDataGrid-footerContainer': {
            borderTop: '1px solid var(--color-border-subtle)',
            backgroundColor: 'var(--color-surface-low)',
            minHeight: '52px',
          },
          '& .MuiTablePagination-root': {
            color: 'var(--color-on-surface-muted)',
            fontSize: '0.6875rem',
          },
          '& .MuiTablePagination-selectLabel, & .MuiTablePagination-displayedRows': {
            fontSize: '0.6875rem',
            color: 'var(--color-on-surface-muted)',
          },
          '& .MuiIconButton-root': {
            color: 'var(--color-on-surface-muted)',
            '&:hover': { backgroundColor: 'rgba(93,137,200,0.08)' },
            '&.Mui-disabled': { color: 'var(--color-border-subtle)' },
          },
        }}
      />
    </Box>
  );
}
