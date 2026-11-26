import type { ReactNode } from 'react'
import { Alert, Box, Button, LinearProgress, Typography } from '@mui/material'
import type { Estado } from '../hooks/useConsulta'

export function Consulta<T>({ estado, repetir, children, recuo = 0 }: {
  estado: Estado<T>; repetir: () => void; children: (dados: T) => ReactNode; recuo?: number
}) {
  if (estado.tipo === 'carregando') return <Box role="status" sx={{ px: recuo, py: 3 }}><LinearProgress aria-label="Carregando dados" /><Typography sx={{ mt: 1 }}>Carregando…</Typography></Box>
  if (estado.tipo === 'erro') return <Box sx={{ px: recuo, py: 2 }}><Alert severity="error">{estado.mensagem}</Alert><Button onClick={repetir} sx={{ mt: 1 }}>Tentar novamente</Button></Box>
  return <>{children(estado.dados)}</>
}
export function Paginacao({ pagina, temProxima, onMudar }: {
  pagina: number; temProxima: boolean; onMudar: (v: number) => void
}) {
  return <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap', mt: 2 }}>
    <Button disabled={pagina === 0} onClick={() => onMudar(pagina - 1)}>Anterior</Button>
    <Typography variant="body2">Página {pagina + 1}</Typography>
    <Button disabled={!temProxima} onClick={() => onMudar(pagina + 1)}>Próxima</Button>
  </Box>
}
export function TituloPagina({ titulo, descricao, acao }: { titulo: string; descricao: string; acao?: ReactNode }) {
  return <Box sx={{ display: 'flex', gap: 2, flexDirection: { xs: 'column', sm: 'row' }, justifyContent: 'space-between', alignItems: { sm: 'center' }, mb: 3 }}>
    <Box><Typography component="h1" variant="h4" sx={{ fontWeight: 750 }}>{titulo}</Typography><Typography color="text.secondary" sx={{ mt: 1 }}>{descricao}</Typography></Box>{acao}
  </Box>
}
export type Aviso = { tipo: 'success' | 'warning'; texto: string }
export const dataBR = (data: string | null) => data ? data.split('-').reverse().join('/') : 'Sem validade'
