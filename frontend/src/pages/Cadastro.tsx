import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import CheckCircleOutlineRounded from '@mui/icons-material/CheckCircleOutlineRounded'
import RadioButtonUncheckedRounded from '@mui/icons-material/RadioButtonUncheckedRounded'
import {
  Alert,
  Box,
  Button,
  TextField,
  Typography,
} from '@mui/material'
import LocalHospitalOutlined from '@mui/icons-material/LocalHospitalOutlined'
import { Link as RouterLink } from 'react-router'
import { criarConta, ErroCadastro } from '../services/auth'
import './Login.css'

export default function Cadastro() {
  const [nome, setNome] = useState('')
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [confirmacao, setConfirmacao] = useState('')
  const [mensagemErro, setMensagemErro] = useState('')
  const [enviando, setEnviando] = useState(false)
  const [contaCriada, setContaCriada] = useState(false)

  const requisicaoEmAndamento = useRef(false)
  const criteriosSenha = [
  {
    texto: 'Uma letra maiúscula',
    atendido: /\p{Lu}/u.test(senha),
  },
  {
    texto: 'Um caractere especial',
    atendido: /[\p{P}\p{S}]/u.test(senha),
  },
  {
    texto: 'Um número',
    atendido: /\p{Nd}/u.test(senha),
  },
]

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    if (requisicaoEmAndamento.current) {
      return
    }

    setMensagemErro('')

    const tamanhoNome = Array.from(nome.trim()).length
    const tamanhoSenha = Array.from(senha).length
    const bytesSenha = new TextEncoder().encode(senha).length

    if (tamanhoNome < 2 || tamanhoNome > 100) {
      setMensagemErro('O nome deve ter entre 2 e 100 caracteres.')
      return
    }

    if (Array.from(email.trim()).length > 100) {
      setMensagemErro('O e-mail deve ter no máximo 100 caracteres.')
      return
    }

    if (tamanhoSenha < 8) {
      setMensagemErro('A senha deve ter pelo menos 8 caracteres.')
      return
    }

    if (bytesSenha > 72) {
      setMensagemErro(
        'A senha ultrapassa 72 bytes. Acentos e emojis podem ocupar mais de um byte.',
      )
      return
    }

    if (senha.includes('\0')) {
      setMensagemErro('A senha contém um caractere não permitido.')
      return
    }
    const criterioPendente = criteriosSenha.find(
  (criterio) => !criterio.atendido,
)

    if (criterioPendente) {
      setMensagemErro(
        `A senha precisa conter: ${criterioPendente.texto.toLowerCase()}.`,
      )
      return
    }

    if (senha !== confirmacao) {
      setMensagemErro('As senhas não coincidem.')
      return
    }

    requisicaoEmAndamento.current = true
    setEnviando(true)

    try {
      await criarConta({ nome, email, senha })

      setNome('')
      setEmail('')
      setSenha('')
      setConfirmacao('')
      setContaCriada(true)
    } catch (erro) {
      setMensagemErro(
        erro instanceof ErroCadastro
          ? erro.message
          : 'Não foi possível confirmar o cadastro. Tente entrar antes de repetir.',
      )
    } finally {
      requisicaoEmAndamento.current = false
      setEnviando(false)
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

  return (
    <Box component="main" className="login-page">
      <Box component="aside" className="login-apresentacao">
        {marca}

        <Box className="login-apresentacao-conteudo">
          <Typography component="p" className="login-eyebrow">
            ORGANIZAÇÃO PARA A ROTINA
          </Typography>

          <Typography component="p" className="login-headline">
            Da entrada
            <br />
            à última unidade.
          </Typography>

          <Typography className="login-apresentacao-texto">
            Medicamentos, lotes e movimentações organizados em um só lugar.
          </Typography>

          <Box component="ul" className="login-features">
            <li>
              <span className="login-feature-dot rosa" aria-hidden="true" />
              Medicamentos
            </li>

            <li>
              <span className="login-feature-dot lilas" aria-hidden="true" />
              Lotes e validades
            </li>

            <li>
              <span className="login-feature-dot verde" aria-hidden="true" />
              Movimentações
            </li>
          </Box>
        </Box>

        <Typography className="login-apresentacao-rodape">
          Sistema de controle de estoque de medicamentos.
        </Typography>
      </Box>

      <Box
        component="section"
        className="login-form-area"
        aria-labelledby="titulo-cadastro"
      >
        <Box className="login-form-wrap">
          <Box className="login-brand-mobile">{marca}</Box>

          <Typography
            component="h1"
            id="titulo-cadastro"
            className="login-title"
          >
            Crie sua conta.
          </Typography>

          <Typography className="login-subtitle">
            Informe seus dados para começar.
          </Typography>

          {contaCriada ? (
            <Box sx={{ mt: 3 }}>
              <Alert severity="success" role="status">
                Cadastro recebido. Aguarde a liberação de um administrador para entrar.
              </Alert>

              <Button
                component={RouterLink}
                to="/login"
                variant="contained"
                className="login-submit"
                fullWidth
                sx={{ mt: 3 }}
              >
                Ir para o login
              </Button>
            </Box>
          ) : (
            <>
              <Box
                component="form"
                method="post"
                onSubmit={enviar}
                aria-busy={enviando}
                className="login-form"
              >
                <TextField
                  id="cadastro-nome"
                  name="nome"
                  label="Nome"
                  autoComplete="name"
                  value={nome}
                  onChange={(evento) => setNome(evento.target.value)}
                  disabled={enviando}
                  className="login-field"
                  required
                  fullWidth
                />

                <TextField
                  id="cadastro-email"
                  name="email"
                  label="E-mail"
                  type="email"
                  autoComplete="username"
                  value={email}
                  onChange={(evento) => setEmail(evento.target.value)}
                  disabled={enviando}
                  className="login-field"
                  required
                  fullWidth
                />

                <TextField
                  id="cadastro-senha"
                  name="senha"
                  label="Senha"
                  type="password"
                  autoComplete="new-password"
                  helperText="Pelo menos 8 caracteres"
                  value={senha}
                  onChange={(evento) => setSenha(evento.target.value)}
                  disabled={enviando}
                  className="login-field"
                  required
                  fullWidth
                />
                  <Box
                    component="ul"
                    aria-label="Requisitos da senha"
                    sx={{
                      listStyle: 'none',
                      margin: 0,
                      padding: 0,
                      display: 'grid',
                      gap: 1,
                    }}
                  >
                    {criteriosSenha.map((criterio) => (
                      <Box
                        component="li"
                        key={criterio.texto}
                        sx={{
                          display: 'flex',
                          alignItems: 'center',
                          gap: 1,
                          color: criterio.atendido ? 'success.dark' : 'text.secondary',
                        }}
                      >
                        {criterio.atendido ? (
                          <CheckCircleOutlineRounded
                            fontSize="small"
                            titleAccess="Requisito atendido"
                          />
                        ) : (
                          <RadioButtonUncheckedRounded
                            fontSize="small"
                            titleAccess="Requisito pendente"
                          />
                        )}

                        <Typography component="span" variant="body2">
                          {criterio.texto}
                        </Typography>
                      </Box>
                    ))}
                  </Box>
                <TextField
                  id="cadastro-confirmacao"
                  name="confirmacao"
                  label="Confirmar senha"
                  type="password"
                  autoComplete="new-password"
                  value={confirmacao}
                  onChange={(evento) => setConfirmacao(evento.target.value)}
                  disabled={enviando}
                  className="login-field"
                  required
                  fullWidth
                />

                {mensagemErro && (
                  <Alert severity="error" role="alert">
                    {mensagemErro}
                  </Alert>
                )}

                <Button
                  type="submit"
                  variant="contained"
                  disabled={enviando}
                  className="login-submit"
                  fullWidth
                >
                  {enviando ? 'Criando conta...' : 'Criar conta'}
                </Button>
              </Box>

              <Button
                component={RouterLink}
                to="/login"
                disabled={enviando}
                fullWidth
                sx={{ mt: 2, textTransform: 'none' }}
              >
                Já tenho uma conta
              </Button>
            </>
          )}

          <Box className="login-notice">



          </Box>
        </Box>
      </Box>
    </Box>
  )
}