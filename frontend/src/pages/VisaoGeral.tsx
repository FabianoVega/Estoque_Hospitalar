import { useState } from 'react'
import {
  Alert,
  Box,
  Chip,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material'

type LoteDemonstracao = {
  id: number
  medicamentoId: number
  medicamento: string
  numero: string
  validade: string
  saldo: number
}

// Data fixa para os exemplos não mudarem conforme o dia do computador.
const dataReferencia = '2026-10-21'

// Dados exclusivamente fictícios, sem ligação com o banco.
const lotes: LoteDemonstracao[] = [
  {
    id: 1,
    medicamentoId: 1,
    medicamento: 'Dipirona 500 mg',
    numero: 'DIP-001',
    validade: '2027-06-30',
    saldo: 85,
  },
  {
    id: 2,
    medicamentoId: 1,
    medicamento: 'Dipirona 500 mg',
    numero: 'DIP-002',
    validade: '2027-08-31',
    saldo: 30,
  },
  {
    id: 3,
    medicamentoId: 2,
    medicamento: 'Paracetamol 750 mg',
    numero: 'PAR-003',
    validade: '2027-08-31',
    saldo: 120,
  },
  {
    id: 4,
    medicamentoId: 3,
    medicamento: 'Omeprazol 20 mg',
    numero: 'OME-010',
    validade: '2026-10-21',
    saldo: 15,
  },
  {
    id: 5,
    medicamentoId: 4,
    medicamento: 'Amoxicilina 500 mg',
    numero: 'AMO-021',
    validade: '2026-10-20',
    saldo: 28,
  },
]

function formatarData(data: string) {
  return data.split('-').reverse().join('/')
}

function SeloValidade({ validade }: { validade: string }) {
  const situacao =
    validade < dataReferencia
      ? { texto: 'Vencido', fundo: '#ffe7ee', cor: '#a61645' }
      : validade === dataReferencia
        ? { texto: 'Vence hoje', fundo: '#fff2cd', cor: '#825b00' }
        : { texto: 'No prazo', fundo: '#def5e9', cor: '#126344' }

  return (
    <Chip
      size="small"
      label={situacao.texto}
      sx={{
        backgroundColor: situacao.fundo,
        color: situacao.cor,
        fontWeight: 600,
      }}
    />
  )
}

export default function VisaoGeral() {
  const [busca, setBusca] = useState('')

  const termo = busca.trim().toLocaleLowerCase('pt-BR')

  const lotesFiltrados = lotes.filter((lote) =>
    `${lote.medicamento} ${lote.numero}`
      .toLocaleLowerCase('pt-BR')
      .includes(termo),
  )

  const indicadores = [
    {
      titulo: 'Medicamentos',
      valor: new Set(lotes.map((lote) => lote.medicamentoId)).size,
      detalhe: 'Medicamentos distintos na demonstração',
      fundo: '#fce7ef',
    },
    {
      titulo: 'Lotes com saldo',
      valor: lotes.filter((lote) => lote.saldo > 0).length,
      detalhe: 'Inclui lotes vencidos',
      fundo: '#eee7ff',
    },
    {
      titulo: 'Vencem hoje',
      valor: lotes.filter(
        (lote) => lote.validade === dataReferencia && lote.saldo > 0,
      ).length,
      detalhe: 'Lotes com saldo na data de referência',
      fundo: '#fff3d5',
    },
    {
      titulo: 'Lotes vencidos',
      valor: lotes.filter(
        (lote) => lote.validade < dataReferencia && lote.saldo > 0,
      ).length,
      detalhe: 'Lotes vencidos ainda com saldo',
      fundo: '#ffe7ee',
    },
  ]

  return (
    <>
      <Typography component="h1" variant="h4" sx={{ fontWeight: 750 }}>
        Visão geral
      </Typography>

      <Typography color="text.secondary" sx={{ mt: 1, mb: 3 }}>
        Acompanhe os lotes e os alertas de vencimento.
      </Typography>

      <Alert severity="info" sx={{ mb: 3 }}>
        Dados fictícios. Referência fixa: {formatarData(dataReferencia)}.
        Nenhuma informação desta página vem do banco.
      </Alert>

      <Box
        sx={{
          display: 'grid',
          gridTemplateColumns: {
            xs: '1fr',
            sm: 'repeat(2, minmax(0, 1fr))',
            lg: 'repeat(4, minmax(0, 1fr))',
          },
          gap: 2,
          mb: 3,
        }}
      >
        {indicadores.map((indicador) => (
          <Paper
            key={indicador.titulo}
            elevation={0}
            sx={{ p: 3, backgroundColor: indicador.fundo }}
          >
            <Typography sx={{ fontWeight: 600 }}>
              {indicador.titulo}
            </Typography>

            <Typography sx={{ fontSize: 36, fontWeight: 750, my: 1 }}>
              {indicador.valor}
            </Typography>

            <Typography variant="body2" color="text.secondary">
              {indicador.detalhe}
            </Typography>
          </Paper>
        ))}
      </Box>

      <Paper variant="outlined" sx={{ p: { xs: 2, md: 3 }, minWidth: 0 }}>
        <Box
          sx={{
            display: 'flex',
            flexDirection: { xs: 'column', md: 'row' },
            justifyContent: 'space-between',
            alignItems: { xs: 'stretch', md: 'center' },
            gap: 2,
            mb: 3,
          }}
        >
          <Box>
            <Typography component="h2" variant="h6" sx={{ fontWeight: 700 }}>
              Estoque por lote
            </Typography>

            <Typography variant="body2" color="text.secondary">
              Busca limitada aos dados desta demonstração.
            </Typography>
          </Box>

          <TextField
            label="Buscar medicamento ou lote"
            size="small"
            value={busca}
            onChange={(evento) => setBusca(evento.target.value)}
            sx={{ width: { xs: '100%', md: 300 } }}
          />
        </Box>

        {lotesFiltrados.length === 0 ? (
          <Typography role="status" color="text.secondary" sx={{ py: 3 }}>
            Nenhum lote encontrado para essa busca.
          </Typography>
        ) : (
          <>
            {/* Tabela para telas grandes. */}
            <TableContainer sx={{ display: { xs: 'none', lg: 'block' } }}>
              <Table aria-label="Estoque fictício por lote">
                <TableHead sx={{ backgroundColor: '#f3f3f7' }}>
                  <TableRow>
                    <TableCell>Medicamento</TableCell>
                    <TableCell>Lote</TableCell>
                    <TableCell>Validade</TableCell>
                    <TableCell align="right">Saldo</TableCell>
                    <TableCell>Situação</TableCell>
                  </TableRow>
                </TableHead>

                <TableBody>
                  {lotesFiltrados.map((lote) => (
                    <TableRow key={lote.id}>
                      <TableCell component="th" scope="row">
                        {lote.medicamento}
                      </TableCell>
                      <TableCell>{lote.numero}</TableCell>
                      <TableCell>{formatarData(lote.validade)}</TableCell>
                      <TableCell align="right">{lote.saldo} un.</TableCell>
                      <TableCell>
                        <SeloValidade validade={lote.validade} />
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>

            {/* Cartões para celulares, tablets e janelas menores. */}
            <Box
              component="ul"
              sx={{
                display: { xs: 'grid', lg: 'none' },
                gap: 2,
                listStyle: 'none',
                p: 0,
                m: 0,
              }}
            >
              {lotesFiltrados.map((lote) => (
                <Paper
                  component="li"
                  variant="outlined"
                  key={lote.id}
                  sx={{ p: 2 }}
                >
                  <Typography component="h3" sx={{ fontWeight: 700, mb: 1 }}>
                    {lote.medicamento}
                  </Typography>

                  <Typography variant="body2" color="text.secondary">
                    Lote: {lote.numero}
                  </Typography>

                  <Typography variant="body2" color="text.secondary">
                    Validade: {formatarData(lote.validade)}
                  </Typography>

                  <Box
                    sx={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      flexWrap: 'wrap',
                      alignItems: 'center',
                      gap: 1,
                      mt: 2,
                    }}
                  >
                    <Typography sx={{ fontWeight: 600 }}>
                      Saldo: {lote.saldo} un.
                    </Typography>

                    <SeloValidade validade={lote.validade} />
                  </Box>
                </Paper>
              ))}
            </Box>
          </>
        )}
      </Paper>
    </>
  )
}