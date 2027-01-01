import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import CheckCircleOutlineRounded from '@mui/icons-material/CheckCircleOutlineRounded'
import RadioButtonUncheckedRounded from '@mui/icons-material/RadioButtonUncheckedRounded'
import LocalHospitalOutlined from '@mui/icons-material/LocalHospitalOutlined'
import { Alert, Box, Button, TextField, Typography } from '@mui/material'
import { Link as RouterLink } from 'react-router'
import {
  confirmarEmailCadastro,
  criarConta,
  ErroCadastro,
  obterConfiguracaoCadastro,
  solicitarCodigoCadastro,
} from '../services/auth'
import './Login.css'

type Etapa = 'carregando' | 'indisponivel' | 'email' | 'codigo' | 'dados' | 'concluida'

const titulos: Record<Etapa, string> = {
  carregando: 'Crie sua conta.',
  indisponivel: 'Crie sua conta.',
  email: 'Crie sua conta.',
  codigo: 'Confirme seu e-mail.',
  dados: 'Crie sua conta.',
  concluida: 'Cadastro recebido.',
}

export default function Cadastro() {
  const [etapa, setEtapa] = useState<Etapa>('carregando')
  const [confirmacaoObrigatoria, setConfirmacaoObrigatoria] = useState(false)
  const [tentativaConfiguracao, setTentativaConfiguracao] = useState(0)
  const [email, setEmail] = useState('')
  const [desafio, setDesafio] = useState('')
  const [codigo, setCodigo] = useState('')
  const [comprovante, setComprovante] = useState('')
  const [reenviarEm, setReenviarEm] = useState(0)
  const [nome, setNome] = useState('')
  const [senha, setSenha] = useState('')
  const [confirmacao, setConfirmacao] = useState('')
  const [mensagemErro, setMensagemErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const requisicaoEmAndamento = useRef(false)

  useEffect(() => {
    const controlador = new AbortController()
    void obterConfiguracaoCadastro(controlador.signal).then((obrigatoria) => {
      if (controlador.signal.aborted) return
      setConfirmacaoObrigatoria(obrigatoria)
      setEtapa(obrigatoria ? 'email' : 'dados')
    }).catch(() => {
      if (!controlador.signal.aborted) setEtapa('indisponivel')
    })
    return () => controlador.abort()
  }, [tentativaConfiguracao])

  useEffect(() => {
    if (reenviarEm === 0) return
    const timer = window.setTimeout(() => setReenviarEm((valor) => Math.max(0, valor - 1)), 1000)
    return () => window.clearTimeout(timer)
  }, [reenviarEm])

  const criteriosSenha = [
    { texto: 'Uma letra maiúscula', atendido: /\p{Lu}/u.test(senha) },
    { texto: 'Um caractere especial', atendido: /[\p{P}\p{S}]/u.test(senha) },
    { texto: 'Um número', atendido: /\p{Nd}/u.test(senha) },
  ]

  async function executar(operacao: () => Promise<void>) {
    if (requisicaoEmAndamento.current) return
    requisicaoEmAndamento.current = true
    setEnviando(true)
    setMensagemErro('')
    try {
      await operacao()
    } catch (erro) {
      if (erro instanceof ErroCadastro && erro.codigo === 'CONFIRMACAO_EMAIL_NECESSARIA') {
        setComprovante('')
        setSenha('')
        setConfirmacao('')
        setEtapa('codigo')
      }
      setMensagemErro(erro instanceof ErroCadastro ? erro.message : 'Tente novamente em instantes.')
    } finally {
      requisicaoEmAndamento.current = false
      setEnviando(false)
    }
  }

  function enviarCodigo() {
    return executar(async () => {
      const pedido = await solicitarCodigoCadastro(email, desafio || undefined)
      setDesafio(pedido.desafio)
      setReenviarEm(pedido.reenviarEm)
      setCodigo('')
      setEtapa('codigo')
    })
  }

  function trocarEmail() {
    setEtapa('email')
    setDesafio('')
    setCodigo('')
    setComprovante('')
    setReenviarEm(0)
    setSenha('')
    setConfirmacao('')
    setMensagemErro('')
  }

  function validarDados() {
    const tamanhoNome = Array.from(nome.trim()).length
    if (tamanhoNome < 2 || tamanhoNome > 100) return 'O nome deve ter entre 2 e 100 caracteres.'
    if (Array.from(email.trim()).length > 100) return 'O e-mail deve ter no máximo 100 caracteres.'
    if (Array.from(senha).length < 8) return 'A senha deve ter pelo menos 8 caracteres.'
    if (new TextEncoder().encode(senha).length > 72) return 'Essa senha é longa demais. Escolha uma senha mais curta.'
    if (senha.includes('\0')) return 'A senha contém um caractere não permitido.'
    const pendente = criteriosSenha.find((criterio) => !criterio.atendido)
    if (pendente) return `A senha precisa conter ${pendente.texto.toLowerCase()}.`
    if (senha !== confirmacao) return 'As senhas não coincidem.'
    return ''
  }

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    if (etapa === 'email') {
      await enviarCodigo()
    } else if (etapa === 'codigo') {
      if (!/^[0-9]{6}$/.test(codigo)) {
        setMensagemErro('Digite os seis números do código.')
        return
      }
      await executar(async () => {
        setComprovante(await confirmarEmailCadastro(email, desafio, codigo))
        setCodigo('')
        setEtapa('dados')
      })
    } else if (etapa === 'dados') {
      const erro = validarDados()
      if (erro) {
        setMensagemErro(erro)
        return
      }
      await executar(async () => {
        await criarConta({ nome, email, senha, comprovante_email: comprovante || undefined })
        setNome('')
        setEmail('')
        setSenha('')
        setConfirmacao('')
        setComprovante('')
        setDesafio('')
        setEtapa('concluida')
      })
    }
  }

  const marca = (
    <Box className="login-brand">
      <Box className="login-brand-mark">
        <LocalHospitalOutlined aria-hidden="true" />
      </Box>
      <Box className="login-brand-copy">
        <strong>Estoque hospitalar</strong>
        <small>Controle de medicamentos</small>
      </Box>
    </Box>
  )

  const botaoPrincipal = etapa === 'email'
    ? 'Enviar código' : etapa === 'codigo' ? 'Confirmar e-mail' : 'Criar conta'

  return (
    <Box component="main" className="login-page">
      <Box component="aside" className="login-apresentacao">
        {marca}
        <Box className="login-apresentacao-conteudo">
          <Typography component="p" className="login-eyebrow">ORGANIZAÇÃO PARA A ROTINA</Typography>
          <Typography component="p" className="login-headline">Da entrada<br />à última unidade.</Typography>
          <Typography className="login-apresentacao-texto">
            Medicamentos, lotes e movimentações organizados em um só lugar.
          </Typography>
          <Box component="ul" className="login-features">
            <li><span className="login-feature-dot rosa" aria-hidden="true" />Medicamentos</li>
            <li><span className="login-feature-dot lilas" aria-hidden="true" />Lotes e validades</li>
            <li><span className="login-feature-dot verde" aria-hidden="true" />Movimentações</li>
          </Box>
        </Box>
        <Typography className="login-apresentacao-rodape">Sistema de controle de estoque de medicamentos.</Typography>
      </Box>

      <Box component="section" className="login-form-area" aria-labelledby="titulo-cadastro">
        <Box className="login-form-wrap">
          <Box className="login-brand-mobile">{marca}</Box>
          <Typography component="h1" id="titulo-cadastro" className="login-title">{titulos[etapa]}</Typography>
          {etapa === 'carregando' && <Typography className="login-subtitle" role="status">Carregando cadastro…</Typography>}
          {etapa === 'indisponivel' && <>
            <Alert severity="error" role="alert" sx={{ mt: 3 }}>Não foi possível carregar o cadastro.</Alert>
            <Button variant="outlined" fullWidth sx={{ mt: 2 }} onClick={() => {
              setEtapa('carregando')
              setTentativaConfiguracao((numero) => numero + 1)
            }}>Tentar novamente</Button>
          </>}
          {etapa === 'concluida' ? (
            <Box sx={{ mt: 3 }}>
              <Alert severity="success" role="status">
                Sua conta está pendente. Aguarde a liberação de um administrador para entrar.
              </Alert>
              <Button component={RouterLink} to="/login" variant="contained" className="login-submit" fullWidth sx={{ mt: 3 }}>
                Ir para o login
              </Button>
            </Box>
          ) : (
            <>
              {(etapa === 'email' || etapa === 'codigo' || etapa === 'dados') && (
                <Box key={etapa} component="form" method="post" onSubmit={enviar} aria-busy={enviando} className="login-form">
                  {etapa === 'email' && (
                    <Typography className="login-subtitle">Informe seu e-mail para receber um código.</Typography>
                  )}
                  {etapa === 'codigo' && <>
                    <Typography className="login-subtitle" sx={{ overflowWrap: 'anywhere' }}>
                      Confira a caixa de entrada de <strong>{email.trim()}</strong>. Digite o código nesta aba.
                    </Typography>
                    <TextField
                      id="cadastro-codigo" name="codigo" label="Código de confirmação" autoComplete="one-time-code"
                      slotProps={{ htmlInput: { inputMode: 'numeric', maxLength: 6 } }}
                      value={codigo} onChange={(evento) => setCodigo(evento.target.value.replace(/[^0-9]/g, '').slice(0, 6))}
                      className="login-field" disabled={enviando} autoFocus required fullWidth
                    />
                  </>}
                  {etapa === 'dados' && <>
                    {confirmacaoObrigatoria && <Alert severity="success" sx={{ overflowWrap: 'anywhere' }}>
                      E-mail confirmado. Agora informe seu nome e crie uma senha.
                    </Alert>}
                    <TextField
                      id="cadastro-nome" name="nome" label="Nome" autoComplete="name"
                      value={nome} onChange={(evento) => setNome(evento.target.value)}
                      className="login-field" disabled={enviando} autoFocus={confirmacaoObrigatoria} required fullWidth
                    />
                  </>}
                  {(etapa === 'email' || (etapa === 'dados' && !confirmacaoObrigatoria)) && (
                    <TextField
                      id="cadastro-email" name="email" label="E-mail" type="email" autoComplete="email"
                      slotProps={{ htmlInput: { maxLength: 100 } }}
                      value={email} onChange={(evento) => setEmail(evento.target.value)}
                      className="login-field" disabled={enviando} required fullWidth
                    />
                  )}
                  {etapa === 'dados' && <>
                    <TextField
                      id="cadastro-senha" name="senha" label="Senha" type="password" autoComplete="new-password"
                      helperText="Pelo menos 8 caracteres" value={senha} onChange={(evento) => setSenha(evento.target.value)}
                      className="login-field" disabled={enviando} required fullWidth
                    />
                    <Box component="ul" aria-label="Requisitos da senha" sx={{ listStyle: 'none', m: 0, p: 0, display: 'grid', gap: 1 }}>
                      {criteriosSenha.map((criterio) => (
                        <Box key={criterio.texto} component="li" sx={{
                          display: 'flex', alignItems: 'center', gap: 1,
                          color: criterio.atendido ? 'success.dark' : 'text.secondary',
                        }}>
                          {criterio.atendido
                            ? <CheckCircleOutlineRounded fontSize="small" titleAccess="Requisito atendido" />
                            : <RadioButtonUncheckedRounded fontSize="small" titleAccess="Requisito pendente" />}
                          <Typography component="span" variant="body2">{criterio.texto}</Typography>
                        </Box>
                      ))}
                    </Box>
                    <TextField
                      id="cadastro-confirmacao" name="confirmacao" label="Confirmar senha" type="password" autoComplete="new-password"
                      value={confirmacao} onChange={(evento) => setConfirmacao(evento.target.value)}
                      className="login-field" disabled={enviando} required fullWidth
                    />
                  </>}
                  {mensagemErro && <Alert severity="error" role="alert">{mensagemErro}</Alert>}
                  <Button type="submit" variant="contained" disabled={enviando} className="login-submit" fullWidth>
                    {enviando ? 'Aguarde…' : botaoPrincipal}
                  </Button>
                  {etapa === 'codigo' && (
                    <Button type="button" disabled={enviando || reenviarEm > 0} onClick={() => void enviarCodigo()} fullWidth>
                      {reenviarEm > 0 ? `Reenviar em ${reenviarEm} s` : 'Reenviar código'}
                    </Button>
                  )}
                  {confirmacaoObrigatoria && (etapa === 'codigo' || etapa === 'dados') && (
                    <Button type="button" onClick={trocarEmail} disabled={enviando} fullWidth>Trocar e-mail</Button>
                  )}
                </Box>
              )}
              <Button component={RouterLink} to="/login" disabled={enviando} fullWidth sx={{ mt: 2, textTransform: 'none' }}>
                Já tenho uma conta
              </Button>
            </>
          )}
        </Box>
      </Box>
    </Box>
  )
}
