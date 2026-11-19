import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link as RouterLink } from 'react-router'
import {
  Alert,
  Box,
  Button,
  TextField,
  Typography,
} from '@mui/material'
import LocalHospitalOutlined from '@mui/icons-material/LocalHospitalOutlined'
import ArrowForwardRounded from '@mui/icons-material/ArrowForwardRounded'
import { AvisoAcesso, ErroLogin, fazerLogin } from '../services/auth'
import './Login.css'


type LoginProps = {
  onEntrar: (token: string) => void
}

export default function Login({ onEntrar }: LoginProps) {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [tipoMensagem, setTipoMensagem] = useState<'error' | 'warning'>('error')
  const [mensagemErro, setMensagemErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  const requisicaoEmAndamento = useRef(false)

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()

    if (requisicaoEmAndamento.current) {
      return
    }

    requisicaoEmAndamento.current = true
    setEnviando(true)
    setMensagemErro('')

    try {
      const token = await fazerLogin(email, senha)

      setSenha('')
      onEntrar(token)
    } catch (erro) {
      setTipoMensagem(erro instanceof AvisoAcesso ? 'warning' : 'error')
      setMensagemErro(
        erro instanceof ErroLogin
          ? erro.message
          : 'Não foi possível entrar. Tente novamente.',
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
        aria-labelledby="titulo-login"
      >
        <Box className="login-form-wrap">
          <Box className="login-brand-mobile">{marca}</Box>



          <Typography
            component="h1"
            id="titulo-login"
            className="login-title"
          >
            Vamos Começar!
          </Typography>

          <Typography className="login-subtitle">
            Entre com sua conta para acessar o estoque.
          </Typography>

          <Box
            component="form"
            method="post"
            onSubmit={enviar}
            aria-busy={enviando}
            className="login-form"
          >
            <TextField
              id="login-email"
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
              id="login-senha"
              name="senha"
              label="Senha"
              type="password"
              autoComplete="current-password"
              value={senha}
              onChange={(evento) => setSenha(evento.target.value)}
              disabled={enviando}
              className="login-field"
              required
              fullWidth
            />

            {mensagemErro && (
              <Alert
                severity={tipoMensagem}
                role={tipoMensagem === 'warning' ? 'status' : 'alert'}
              >
                {mensagemErro}
              </Alert>
            )}

            <Button
              type="submit"
              variant="contained"
              disabled={enviando}
              endIcon={!enviando ? <ArrowForwardRounded /> : undefined}
              className="login-submit"
              fullWidth
            >
              {enviando ? 'Entrando...' : 'Entrar no sistema'}
            </Button>
          </Box>

          <Box className="login-criar-conta">

                <Typography variant="body2" color="text.secondary">
                    Ainda não possui uma conta?
                </Typography>

                <Button
                    component={RouterLink}
                    to="/criar-conta"
                    disabled={enviando}
                    sx={{ textTransform: 'none' }}
                >
                    Criar conta
                </Button>



          </Box>
        </Box>
      </Box>
    </Box>
  )
}