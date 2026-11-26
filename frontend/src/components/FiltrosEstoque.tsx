import { Box, Button, MenuItem, TextField } from '@mui/material'
import type { FormEvent } from 'react'
import type { Grupo } from '../services/cadastros'

export default function FiltrosEstoque({ grupo, onGrupo, texto, onTexto, onBuscar }: {
  grupo: Grupo | ''
  onGrupo: (grupo: Grupo | '') => void
  texto: string
  onTexto: (texto: string) => void
  onBuscar: () => void
}) {
  const textoLongo = Array.from(texto.trim()).length > 100

  function buscar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (!textoLongo) onBuscar()
  }

  return (
    <Box component="form" onSubmit={buscar} sx={{
      display: 'flex', flexWrap: 'wrap', alignItems: 'flex-start', gap: 1.5,
    }}>
      <TextField
        select
        label="Grupo"
        size="small"
        value={grupo || 'todos'}
        onChange={(evento) => onGrupo(evento.target.value === 'todos' ? '' : evento.target.value as Grupo)}
        sx={{ flex: '1 1 148px', minWidth: 0, maxWidth: { sm: 178 } }}
      >
        <MenuItem value="todos">Todos os grupos</MenuItem>
        <MenuItem value="medicamento">Medicamentos</MenuItem>
        <MenuItem value="material">Materiais</MenuItem>
      </TextField>
      <TextField
        type="search"
        label="Item ou lote"
        size="small"
        value={texto}
        onChange={(evento) => onTexto(evento.target.value)}
        error={textoLongo}
        helperText={textoLongo ? 'Use até 100 caracteres.' : undefined}
        sx={{ flex: { xs: '2 1 130px', sm: '2 1 185px' }, minWidth: 0 }}
      />
      <Button type="submit" variant="outlined" disabled={textoLongo}>Buscar</Button>
    </Box>
  )
}
