import VisaoGeral from './pages/VisaoGeral'
import Lotes from './pages/Lotes'
import { useCallback, useEffect, useState } from 'react'
import Login from './pages/Login'
import Cadastro from './pages/Cadastro'
import { obterUsuarioAtual, SessaoRecusada } from './services/auth'
import type { UsuarioAtual } from './services/auth'
import Medicamentos from './pages/Medicamentos'
import {
  Alert,
  Box,
  Chip,
  CssBaseline,
  Drawer,
  IconButton,
  Paper,
  Button,
  ThemeProvider,
  Typography,
  createTheme,
} from '@mui/material'
import {
  ArrowDownwardOutlined,
  ArrowUpwardOutlined,
  AssessmentOutlined,
  DashboardOutlined,
  HistoryOutlined,
  Inventory2Outlined,
  LocalHospitalOutlined,
  MedicationOutlined,
  MenuOutlined,
} from '@mui/icons-material'
import {
  BrowserRouter,
  Navigate,
  NavLink,
  Route,
  Routes,
} from 'react-router'

const larguraMenu = 248

const tema = createTheme({
  palette: {
    primary: {
      main: '#371c38',
    },
    background: {
      default: '#f7f7fa',
      paper: '#ffffff',
    },
    text: {
      primary: '#211a29',
      secondary: '#6f687a',
    },
  },
  typography: {
    fontFamily: '"Segoe UI", Arial, sans-serif',
  },
  shape: {
    borderRadius: 16,
  },
})

const paginas = [
  {
    caminho: '/',
    titulo: 'Visão geral',
    descricao: 'Acompanhe o estoque e os alertas de vencimento.',
    Icone: DashboardOutlined,
  },
  {
    caminho: '/medicamentos',
    titulo: 'Medicamentos',
    descricao: 'Consulte e gerencie os medicamentos cadastrados.',
    Icone: MedicationOutlined,
  },
  {
    caminho: '/lotes',
    titulo: 'Lotes',
    descricao: 'Acompanhe os lotes, seus saldos e validades.',
    Icone: Inventory2Outlined,
  },
  {
    caminho: '/entradas',
    titulo: 'Entradas',
    descricao: 'Registre o recebimento de medicamentos por lote.',
    Icone: ArrowDownwardOutlined,
  },
  {
    caminho: '/saidas',
    titulo: 'Saídas',
    descricao: 'Registre as retiradas de medicamentos por lote.',
    Icone: ArrowUpwardOutlined,
  },
  {
    caminho: '/historico',
    titulo: 'Histórico',
    descricao: 'Consulte os registros das movimentações.',
    Icone: HistoryOutlined,
  },
  {
    caminho: '/relatorios',
    titulo: 'Relatórios',
    descricao: 'Analise o estoque, os vencimentos e as movimentações.',
    Icone: AssessmentOutlined,
  },
]

type PaginaProps = {
  titulo: string
  descricao: string
}

function PaginaEmConstrucao({ titulo, descricao }: PaginaProps) {
  return (
    <>
      <Typography
        component="h1"
        variant="h4"
        sx={{ fontWeight: 750, mb: 1 }}
      >
        {titulo}
      </Typography>

      <Typography color="text.secondary" sx={{ mb: 4 }}>
        {descricao}
      </Typography>

      <Paper variant="outlined" sx={{ p: { xs: 2, md: 3 } }}>
        <Alert severity="info">
          Esta seção ainda está em construção e não consulta dados reais.
        </Alert>

        <Typography sx={{ mt: 3, fontWeight: 600 }}>
          A estrutura de navegação já está preparada.
        </Typography>

        <Typography color="text.secondary" sx={{ mt: 1 }}>
          Os formulários, as tabelas e a conexão com a API serão adicionados
          nos próximos blocos.
        </Typography>
      </Paper>
    </>
  )
}

function Layout({
  tokenAcesso,
  onSair,
}: {
  tokenAcesso: string
  onSair: () => void
}) {
  const [menuAberto, setMenuAberto] = useState(false)
  const [usuarioAtual, setUsuarioAtual] = useState<UsuarioAtual | null>(null)
  const [erroPerfil, setErroPerfil] = useState('')
  const [tentativa, setTentativa] = useState(0)

  useEffect(() => {
    let ignorarResposta = false
    const controlador = new AbortController()

    const temporizador = window.setTimeout(() => {
      controlador.abort()
    }, 15000)

    setUsuarioAtual(null)
    setErroPerfil('')

    obterUsuarioAtual(tokenAcesso, controlador.signal)
      .then((usuario) => {
        if (!ignorarResposta) {
          setUsuarioAtual(usuario)
        }
      })
      .catch((erro: unknown) => {
        if (ignorarResposta) {
          return
        }

        if (erro instanceof SessaoRecusada) {
          onSair()
          return
        }

        setErroPerfil(
          'Não foi possível carregar seu perfil. Verifique a conexão e tente novamente.',
        )
      })
      .finally(() => {
        window.clearTimeout(temporizador)
      })

    return () => {
      ignorarResposta = true
      window.clearTimeout(temporizador)
      controlador.abort()
    }
  }, [tokenAcesso, onSair, tentativa])

  if (usuarioAtual === null) {
    return (
      <Box
        component="main"
        aria-busy={!erroPerfil}
        sx={{ p: { xs: 2, sm: 4 } }}
      >
        {erroPerfil ? (
          <>
            <Alert severity="error">{erroPerfil}</Alert>

            <Button
              variant="contained"
              onClick={() => setTentativa((anterior) => anterior + 1)}
              sx={{ mt: 2 }}
            >
              Tentar novamente
            </Button>

            <Button onClick={onSair} sx={{ mt: 2, ml: 1 }}>
              Voltar ao login
            </Button>
          </>
        ) : (
          <Typography role="status">
            Carregando seu perfil…
          </Typography>
        )}
      </Box>
    )
  }

  const conteudoMenu = (
    <Box sx={{ p: 2 }}>
      <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center', p: 1 }}>
        <LocalHospitalOutlined sx={{ fontSize: 32 }} />

        <Box>
          <Typography sx={{ fontWeight: 700 }}>
            Estoque hospitalar
          </Typography>

          <Typography sx={{ fontSize: 12, color: '#d9c9d9' }}>
            Controle de medicamentos
          </Typography>
        </Box>
      </Box>

      <nav aria-label="Navegação principal" className="menu-links">
        {paginas.map(({ caminho, titulo, Icone }) => (
          <NavLink
            key={caminho}
            to={caminho}
            end={caminho === '/'}
            onClick={() => setMenuAberto(false)}
            className={({ isActive }) =>
              `menu-link${isActive ? ' menu-link-ativo' : ''}`
            }
          >
            <Icone aria-hidden="true" />
            <span>{titulo}</span>
          </NavLink>
        ))}
      </nav>
    </Box>
  )

  const estiloMenu = {
    width: larguraMenu,
    boxSizing: 'border-box',
    backgroundColor: '#301b30',
    color: '#ffffff',
    borderRight: 'none',
  }

  return (
    <Box sx={{ display: 'flex', minHeight: '100dvh' }}>
      <Box
        component="aside"
        sx={{
          width: { md: larguraMenu },
          flexShrink: { md: 0 },
        }}
      >
        <Drawer
          variant="temporary"
          open={menuAberto}
          onClose={() => setMenuAberto(false)}
          sx={{
            display: { xs: 'block', md: 'none' },
            '& .MuiDrawer-paper': estiloMenu,
          }}
        >
          {conteudoMenu}
        </Drawer>

        <Drawer
          variant="permanent"
          sx={{
            display: { xs: 'none', md: 'block' },
            '& .MuiDrawer-paper': estiloMenu,
          }}
        >
          {conteudoMenu}
        </Drawer>
      </Box>

      <Box
        component="main"
        sx={{
          flexGrow: 1,
          minWidth: 0,
          p: { xs: 2, sm: 3, lg: 4 },
        }}
      >
        <Box
          component="header"
          sx={{
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            gap: 2,
            mb: 4,
          }}
        >
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <IconButton
              aria-label="Abrir menu de navegação"
              onClick={() => setMenuAberto(true)}
              sx={{ display: { md: 'none' } }}
            >
              <MenuOutlined />
            </IconButton>

            <Typography color="text.secondary">
              Estoque hospitalar
            </Typography>
          </Box>

          <Box
          sx={{
            display:'flex',
            alignItems: 'center',
            justifyContent: 'flex-end',
            flexWrap: 'wrap',
              gap: 1,
          }}
        >
          <Typography
          variant="body2"
          sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}
        >
          {usuarioAtual.nome}
        </Typography>

        <Chip
          label={
            usuarioAtual.funcao === 'farmaceutico'
              ? 'Farmacêutico'
              : usuarioAtual.funcao || 'Sem função atribuída'
          }
          size="small"
          variant="outlined"
        />
          <Chip label="Painel demonstrativo" size="small" variant="outlined" />

          <Button variant="outlined" size="small" onClick={onSair}>
            Sair
          </Button>
        </Box>         
      </Box>

        <Routes>
          {paginas.map(({ caminho, titulo, descricao }) => (
            <Route
              key={caminho}
              path={caminho}
                element={
                  caminho === '/' ? (
                    <VisaoGeral />
                  ) : caminho === '/medicamentos' ? (
                    <Medicamentos
                      tokenAcesso={tokenAcesso}
                      onSair={onSair}
                      podeGerenciar={usuarioAtual.funcao === 'farmaceutico'}
                    />

                  ) : caminho === '/lotes' ? (
                    <Lotes
                        tokenAcesso={tokenAcesso}
                        onSair={onSair}
                        podeGerenciar={usuarioAtual.funcao === 'farmaceutico'}
                      />
                  ) : (
                    <PaginaEmConstrucao
                      titulo={titulo}
                      descricao={descricao}
                    />
                  )
                }
            />
          ))}

          <Route
            path="*"
            element={
              <PaginaEmConstrucao
                titulo="Página não encontrada"
                descricao="Use o menu para acessar uma seção do sistema."
              />
            }
          />
        </Routes>

        <Typography
          component="footer"
          color="text.secondary"
          sx={{ mt: 4, fontSize: 12 }}
        >
          Ambiente de desenvolvimento — sem conexão com a API nesta etapa.
        </Typography>
      </Box>
    </Box>
  )
}

export default function App() {
  const [tokenAcesso, setTokenAcesso] = useState<string | null>(null)
  const encerrarSessao = useCallback(() => {
  setTokenAcesso(null)
  }, [])

  return (
    <ThemeProvider theme={tema}>
      <CssBaseline />

      <BrowserRouter>
        <Routes>
          <Route
            path="/login"
            element={
              tokenAcesso ? (
                <Navigate to="/" replace />
              ) : (
                <Login onEntrar={setTokenAcesso} />
              )
            }
          />
          <Route
            path="/criar-conta"
            element={
              tokenAcesso ? (
                <Navigate to="/" replace />
              ) : (
                <Cadastro />
              )
            }
          />
          <Route
            path="/*"
            element={
              tokenAcesso ? (
                <Layout
                  tokenAcesso={tokenAcesso}
                  onSair={encerrarSessao}
                />
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  )
}