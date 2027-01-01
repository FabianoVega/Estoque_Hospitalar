import { useCallback, useId, useState } from 'react'
import type { FormEvent } from 'react'
import { Alert, Box, Button, Chip, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel, MenuItem, Paper, Switch, TextField, Typography } from '@mui/material'
import { Consulta, Paginacao, TituloPagina } from '../components/Consulta'
import type { Aviso } from '../components/Consulta'
import { useConsulta } from '../hooks/useConsulta'
import { useOperacao } from '../hooks/useOperacao'
import { atualizarAcesso, listarUsuarios, nomesPerfis } from '../services/usuarios'
import type { Perfil, UsuarioAdministracao } from '../services/usuarios'
type Props = { tokenAcesso: string; onSair: () => void; usuarioId: number }
export default function Usuarios({ tokenAcesso, onSair, usuarioId }: Props) {
  const [pagina, setPagina] = useState(0)
  const [selecionado, setSelecionado] = useState<UsuarioAdministracao | null>(null)
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const carregar = useCallback((s: AbortSignal) => listarUsuarios(tokenAcesso, pagina, s), [tokenAcesso, pagina])
  const consulta = useConsulta(carregar, onSair)
  return <><TituloPagina titulo="Acessos e usuários" descricao="Libere contas, atribua perfis e desative acessos. As alterações ficam registradas na auditoria." />
    {aviso && <Alert severity={aviso.tipo} onClose={() => setAviso(null)} sx={{ mb: 2 }}>{aviso.texto}</Alert>}
    <Paper variant="outlined" sx={{ p: { xs: 2, sm: 3 } }}><Consulta estado={consulta.estado} repetir={consulta.repetir}>{dados => <>
      <Box sx={{ display: 'grid', gap: 2 }}>{dados.itens.map(u => <Paper variant="outlined" component="article" key={u.id} sx={{ p: 2, display: 'flex', gap: 2, flexWrap: 'wrap', justifyContent: 'space-between', alignItems: 'center' }}>
        <Box sx={{ minWidth: 0, overflowWrap: 'anywhere' }}>
          <Typography component="h2" variant="h6">{u.nome}</Typography>
          <Typography color="text.secondary">{u.email}</Typography>
          <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap', mt: 1 }}>
            <Chip size="small" variant="outlined" label={u.admin ? 'Administrador' : nomesPerfis[u.funcao] ?? 'Perfil desconhecido'} />
            <Chip size="small" label={u.ativo ? 'Ativo' : u.funcao ? 'Desativado' : 'Aguardando liberação'} sx={{ bgcolor: u.ativo ? '#def5e9' : '#fff3d5' }} />
            {u.email_confirmado_em && <Chip size="small" variant="outlined" color="success" label="E-mail confirmado" />}
          </Box>
        </Box>
        <Button variant="outlined" disabled={u.admin || u.id === usuarioId} onClick={() => setSelecionado(u)}>Gerenciar acesso</Button>
      </Paper>)}</Box>
      {!dados.itens.length && <Alert severity="info">Nenhum usuário nesta página.</Alert>}<Paginacao {...{ pagina }} temProxima={dados.temProxima} onMudar={setPagina} />
    </>}</Consulta></Paper>
    {selecionado && <Editor {...{ tokenAcesso, onSair }} usuario={selecionado} fechar={() => setSelecionado(null)} concluir={v => { setSelecionado(null); setAviso(v); consulta.repetir() }} />}
  </>
}
function Editor({ tokenAcesso, onSair, usuario, fechar, concluir }: { tokenAcesso: string; onSair: () => void; usuario: UsuarioAdministracao; fechar: () => void; concluir: (v: Aviso) => void }) {
  const [funcao, setFuncao] = useState<Perfil>((Object.hasOwn(nomesPerfis, usuario.funcao) ? usuario.funcao : '') as Perfil)
  const [ativo, setAtivo] = useState(usuario.ativo)
  const [validacao, setValidacao] = useState('')
  const op = useOperacao(onSair)
  const titulo = useId()
  function encerrar() { if (op.enviando) return; fechar(); if (op.incerto) concluir({ tipo: 'warning', texto: 'Confira a situação da conta antes de repetir a alteração.' }) }
  function enviar(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); if (op.incerto || op.enviando) return
    if (ativo && !funcao) { setValidacao('Escolha um perfil para liberar o acesso.'); return }
    void op.executar(() => atualizarAcesso(tokenAcesso, usuario.id, funcao, ativo), () => concluir({ tipo: 'success', texto: 'Acesso atualizado com sucesso.' }))
  }
  return <Dialog open fullWidth maxWidth="sm" onClose={encerrar} aria-labelledby={titulo}><Box component="form" onSubmit={enviar} aria-busy={op.enviando}>
    <DialogTitle id={titulo}>Gerenciar acesso</DialogTitle><DialogContent dividers><Box sx={{ display: 'grid', gap: 2, pt: 1 }}>
      <Typography sx={{ fontWeight: 600 }}>{usuario.nome}</Typography><Typography sx={{ overflowWrap: 'anywhere' }}>{usuario.email}</Typography>
      <TextField select label="Perfil" value={funcao} onChange={e => { setFuncao(e.target.value as Perfil); setValidacao('') }} disabled={op.enviando || op.incerto}>{Object.entries(nomesPerfis).map(([v, nome]) => <MenuItem key={v} value={v}>{nome}</MenuItem>)}</TextField>
      <FormControlLabel control={<Switch checked={ativo} onChange={(_, v) => setAtivo(v)} disabled={op.enviando || op.incerto} />} label="Acesso ativo" />
      <Alert severity={ativo ? 'info' : 'warning'}>{ativo ? 'A conta poderá acessar o sistema com as permissões do perfil selecionado.' : 'A conta ficará sem acesso, inclusive com um token emitido anteriormente.'}</Alert>
      {(validacao || op.erro) && <Alert severity={op.incerto ? 'warning' : 'error'}>{validacao || op.erro}</Alert>}
    </Box></DialogContent><DialogActions sx={{ p: 2 }}><Button onClick={encerrar} disabled={op.enviando}>{op.incerto ? 'Fechar e conferir' : 'Cancelar'}</Button><Button variant="contained" type="submit" disabled={op.enviando || op.incerto}>{op.enviando ? 'Salvando…' : 'Confirmar acesso'}</Button></DialogActions>
  </Box></Dialog>
}
