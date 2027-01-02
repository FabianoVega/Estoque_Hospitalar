import { useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { Link as RouterLink, useNavigate } from 'react-router'
import {
  Alert,
  Box,
  Button,
  TextField,
  Typography,
} from '@mui/material'
import LocalHospitalOutlined from '@mui/icons-material/LocalHospitalOutlined'
import { AvisoAcesso, ErroLogin, fazerLogin } from '../services/auth'
import './Login.css'
import type { Demonstracao } from '../services/apresentacao'


type LoginProps = {
  onEntrar: (token: string) => void
  demonstracao: Demonstracao | null
}

export default function Login({ onEntrar, demonstracao }: LoginProps) {
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [tipoMensagem, setTipoMensagem] = useState<'error' | 'warning'>('error')
  const [mensagemErro, setMensagemErro] = useState('')
  const [enviando, setEnviando] = useState(false)

  const requisicaoEmAndamento = useRef(false)

  async function enviar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault()
    await autenticar(email, senha)
  }

  async function autenticar(emailAcesso: string, senhaAcesso: string) {
    if (requisicaoEmAndamento.current) {
      return
    }

    requisicaoEmAndamento.current = true
    setEnviando(true)
    setMensagemErro('')

    try {
      const token = await fazerLogin(emailAcesso, senhaAcesso)

      setSenha('')
      onEntrar(token)
    } catch (erro) {
      if (erro instanceof AvisoAcesso) {
        setSenha('')
        navigate('/aguardando-liberacao', { replace: true })
        return
      }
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
        <small>Medicamentos e materiais</small>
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
            Medicamentos, materiais, lotes e movimentações organizados em um só lugar.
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
          Sistema de controle de estoque hospitalar.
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

          {demonstracao && <Box sx={{ p: 2.5, mb: 3, bgcolor: '#eee7ff', borderRadius: 3 }}>
            <Typography component="h2" variant="h6" sx={{ fontWeight: 700 }}>Conheça o projeto</Typography>
            <Typography variant="body2" sx={{ mt: 1, mb: 2 }}>
              Explore medicamentos, materiais, lotes e histórico com dados fictícios.
              O acesso de visitante permite apenas consultas, sem criar uma conta.
            </Typography>
            <Button variant="contained" fullWidth disabled={enviando}
              onClick={() => autenticar(demonstracao.email, demonstracao.senha)}>
              {enviando ? 'Entrando...' : 'Explorar demonstração'}
            </Button>
          </Box>}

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
              className="login-submit"
              fullWidth
            >
              {enviando ? 'Entrando...' : 'Entrar no sistema'}
            </Button>
          </Box>

          {!demonstracao && <Box className="login-criar-conta">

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



          </Box>}
        </Box>
      </Box>
    </Box>
  )
}
