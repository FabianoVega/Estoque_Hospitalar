import type { ReactNode } from 'react'
import { Box, Button, Paper, Table, TableContainer } from '@mui/material'
import AddOutlined from '@mui/icons-material/AddOutlined'

export const focoBotao = {
  '&.Mui-focusVisible': { outline: '2px solid', outlineColor: 'primary.main', outlineOffset: 2 },
}

export function BotaoNovoCadastro({ children, onClick, disabled }: {
  children: ReactNode
  onClick: () => void
  disabled?: boolean
}) {
  return (
    <Button
      type="button"
      variant="contained"
      startIcon={<AddOutlined />}
      aria-haspopup="dialog"
      onClick={onClick}
      disabled={disabled}
      sx={{ ...focoBotao, flexShrink: 0, minHeight: 46, whiteSpace: 'nowrap' }}
    >
      {children}
    </Button>
  )
}

export function PainelCadastros({ filtros, acao, children }: {
  filtros: ReactNode
  acao?: ReactNode
  children: ReactNode
}) {
  return (
    <Paper variant="outlined">
      <Box sx={{
        position: 'sticky',
        top: 0,
        zIndex: 1,
        display: 'flex',
        flexDirection: { xs: 'column', sm: 'row' },
        flexWrap: 'wrap',
        alignItems: { sm: 'center' },
        justifyContent: 'space-between',
        gap: 1.5,
        px: { xs: 2, sm: 2.5 },
        py: 2,
        bgcolor: 'background.paper',
        borderTopLeftRadius: 'inherit',
        borderTopRightRadius: 'inherit',
        borderBottom: 1,
        borderColor: 'divider',
      }}>
        <Box role="group" aria-label="Filtros da lista" sx={{ flex: 1, minWidth: 0 }}>
          {filtros}
        </Box>
        {acao}
      </Box>
      {children}
    </Paper>
  )
}

export function TabelaRegistros({ titulo, children }: { titulo: string; children: ReactNode }) {
  return (
    <TableContainer sx={{ borderBottomLeftRadius: 'inherit', borderBottomRightRadius: 'inherit' }}>
      <Table
        size="small"
        aria-label={titulo}
        sx={{
          tableLayout: 'fixed',
          '& .MuiTableCell-root': {
            px: { xs: 1.25, sm: 2.5 },
            overflowWrap: 'anywhere',
          },
          '& .MuiTableCell-body': { py: 1.25 },
          '& tbody tr:nth-of-type(even)': { bgcolor: '#faf7fb' },
          '& tbody tr:last-child > *': { borderBottom: 0 },
        }}
      >
        {children}
      </Table>
    </TableContainer>
  )
}
