import { lazy, Suspense, useCallback, useEffect, useState } from 'react'
import Login from './pages/Login'
import Cadastro from './pages/Cadastro'
import AguardandoLiberacao from './pages/AguardandoLiberacao'
import { obterUsuarioAtual, SessaoRecusada } from './services/auth'
import type { UsuarioAtual } from './services/auth'
import { obterDemonstracao } from './services/apresentacao'
import { nomesPerfis } from './services/usuarios'
import {
  Alert, Box, Button, Chip, Collapse, CssBaseline, Drawer, IconButton,
  LinearProgress, ThemeProvider, Typography, createTheme,
} from '@mui/material'
import {
  ArrowDownwardOutlined, ArrowUpwardOutlined, DashboardOutlined,
  ExpandLessOutlined, ExpandMoreOutlined, FolderOutlined, HistoryOutlined, Inventory2Outlined,
  LocalHospitalOutlined, MedicalServicesOutlined, MedicationOutlined, MenuOutlined,
  PeopleOutlined, CategoryOutlined, PlaceOutlined,
} from '@mui/icons-material'
import { BrowserRouter, Navigate, NavLink, Route, Routes, useLocation } from 'react-router'

const VisaoGeral = lazy(() => import('./pages/VisaoGeral'))
const Itens = lazy(() => import('./pages/Itens'))
const Lotes = lazy(() => import('./pages/LotesEstoque'))
const Cadastros = lazy(() => import('./pages/Cadastros'))
const Usuarios = lazy(() => import('./pages/Usuarios'))
const Movimentacoes = lazy(() => import('./pages/Movimentacoes'))
const Historico = lazy(() => import('./pages/Historico'))

const larguraMenu = 248
const tema = createTheme({
  palette: {
    primary: { main: '#371c38' },
    background: { default: '#f7f7fa', paper: '#ffffff' },
    text: { primary: '#211a29', secondary: '#6f687a' },
  },
  typography: { fontFamily: '"Segoe UI", Arial, sans-serif', body1: { fontSize: '1rem' }, body2: { fontSize: '0.875rem' } },
  shape: { borderRadius: 16 },
  components: {
    MuiButton: { defaultProps: { disableElevation: true }, styleOverrides: { root: { textTransform: 'none', minHeight: 44, fontWeight: 600, borderRadius: 12 }, contained: { paddingInline: 20 } } },
    MuiTextField: { defaultProps: { fullWidth: true } },
    MuiTableHead: { styleOverrides: { root: { backgroundColor: '#eee8f3' } } },
    MuiTableCell: { styleOverrides: { root: { fontSize: '0.875rem' }, head: { fontWeight: 600 } } },
    MuiDialogActions: { styleOverrides: { root: { flexWrap: 'wrap' } } },
    MuiPaper: { styleOverrides: { outlined: { borderColor: '#e5dfe8' } } },
    MuiInputLabel: { styleOverrides: { root: { fontSize: '0.9375rem' } } },
  },
})
const paginas = [
  { caminho: '/', titulo: 'Visão geral', Icone: DashboardOutlined },
  { caminho: '/medicamentos', titulo: 'Medicamentos', Icone: MedicationOutlined },
  { caminho: '/materiais', titulo: 'Materiais', Icone: MedicalServicesOutlined },
  { caminho: '/lotes', titulo: 'Lotes', Icone: Inventory2Outlined },
  { caminho: '/entradas', titulo: 'Entradas', Icone: ArrowDownwardOutlined },
  { caminho: '/saidas', titulo: 'Saídas', Icone: ArrowUpwardOutlined },
  { caminho: '/historico', titulo: 'Histórico', Icone: HistoryOutlined },
]
function Layout({ tokenAcesso, onSair, demonstracao }: { tokenAcesso: string; onSair: () => void; demonstracao: boolean }) {
  const local = useLocation()
  const [menuAberto, setMenuAberto] = useState(false)
  const [cadastrosAbertos, setCadastrosAbertos] = useState(() => local.pathname.startsWith('/cadastros/'))
  const [usuarioAtual, setUsuarioAtual] = useState<UsuarioAtual | null>(null)
  const [erroPerfil, setErroPerfil] = useState('')
  const [tentativa, setTentativa] = useState(0)
  useEffect(() => {
    let vigente = true
    const controlador = new AbortController()
    const prazo = window.setTimeout(() => controlador.abort(), 15000)
    obterUsuarioAtual(tokenAcesso, controlador.signal).then(u => {
      if (vigente) { setUsuarioAtual(u); setErroPerfil('') }
    }).catch((erro: unknown) => {
      if (!vigente) return
      if (erro instanceof SessaoRecusada) { onSair(); return }
      setErroPerfil('Não foi possível carregar seu perfil. Verifique a conexão e tente novamente.')
    }).finally(() => window.clearTimeout(prazo))
    return () => { vigente = false; controlador.abort(); window.clearTimeout(prazo) }
  }, [tokenAcesso, onSair, tentativa])
  useEffect(() => {
    const atualizar = () => setTentativa(v => v + 1)
    window.addEventListener('focus', atualizar)
    return () => window.removeEventListener('focus', atualizar)
  }, [])

  if (!usuarioAtual) return <Box component="main" sx={{ p: 4 }}>{erroPerfil ? <><Alert severity="error">{erroPerfil}</Alert><Button onClick={() => setTentativa(v => v + 1)}>Tentar novamente</Button><Button onClick={onSair}>Voltar ao login</Button></> : <><LinearProgress /><Typography sx={{ mt: 2 }} role="status">Carregando seu perfil…</Typography></>}</Box>
  const farmaceutico = usuarioAtual.funcao === 'farmaceutico'
  const podeGerenciarCadastros = usuarioAtual.admin || farmaceutico
  const podeSair = farmaceutico || usuarioAtual.funcao === 'enfermagem'
  const props = { tokenAcesso, onSair }
  const permitido = (caminho: string) => caminho === '/entradas' ? farmaceutico : caminho === '/saidas' ? podeSair : true
  const negado = <Alert severity="warning">Seu perfil não tem acesso a esta seção.</Alert>
  function link(caminho: string, titulo: string, Icone: typeof FolderOutlined) {
    return <NavLink key={caminho} to={caminho} end={caminho === '/'} onClick={() => setMenuAberto(false)} className={({ isActive }) => `menu-link${isActive ? ' menu-link-ativo' : ''}`}><Icone aria-hidden="true" /><span>{titulo}</span></NavLink>
  }
  const cadastrosExpandido = cadastrosAbertos
  const conteudoMenu = <Box sx={{ p: 2 }}>
    <Box sx={{ display: 'flex', gap: 1.5, alignItems: 'center', p: 1 }}><LocalHospitalOutlined sx={{ fontSize: 32 }} /><Box><Typography sx={{ fontWeight: 700 }}>Estoque hospitalar</Typography><Typography sx={{ fontSize: '0.875rem', color: '#d9c9d9' }}>Medicamentos e materiais</Typography></Box></Box>
    <nav aria-label="Navegação principal" className="menu-links">
      {paginas.filter(p => permitido(p.caminho)).map(p => link(p.caminho, p.titulo, p.Icone))}
      {podeGerenciarCadastros && <>
        <Button onClick={() => setCadastrosAbertos(v => !v)} aria-expanded={cadastrosExpandido} aria-controls="submenu-cadastros" startIcon={<FolderOutlined />} endIcon={cadastrosExpandido ? <ExpandLessOutlined /> : <ExpandMoreOutlined />} sx={{ color: 'white', justifyContent: 'flex-start', px: 2, gap: 1 }}>Cadastros</Button>
        <Collapse in={cadastrosExpandido} id="submenu-cadastros"><Box sx={{ pl: 1, display: 'grid', gap: 1 }}>{link('/cadastros/categorias', 'Categorias de itens', CategoryOutlined)}{link('/cadastros/locais-destino', 'Locais de destino', PlaceOutlined)}</Box></Collapse>
      </>}
      {usuarioAtual.admin && link('/usuarios', 'Acessos e usuários', PeopleOutlined)}
    </nav>
  </Box>
  const estiloMenu = { width: larguraMenu, boxSizing: 'border-box', backgroundColor: '#301b30', color: '#ffffff', borderRight: 'none' }
  return <Box sx={{ display: 'flex', minHeight: '100dvh' }}>
    <Box component="aside" sx={{ width: { md: larguraMenu }, flexShrink: { md: 0 } }}>
      <Drawer variant="temporary" open={menuAberto} onClose={() => setMenuAberto(false)} sx={{ display: { xs: 'block', md: 'none' }, '& .MuiDrawer-paper': estiloMenu }}>{conteudoMenu}</Drawer>
      <Drawer variant="permanent" sx={{ display: { xs: 'none', md: 'block' }, '& .MuiDrawer-paper': estiloMenu }}>{conteudoMenu}</Drawer>
    </Box>
    <Box component="main" sx={{ flexGrow: 1, minWidth: 0, p: { xs: 2, sm: 3, lg: 4 } }}>
      <Box component="header" sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 2, flexWrap: 'wrap', mb: 4 }}>
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}><IconButton aria-label="Abrir menu de navegação" onClick={() => setMenuAberto(true)} sx={{ display: { md: 'none' } }}><MenuOutlined /></IconButton><Typography color="text.secondary">Estoque hospitalar</Typography></Box>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'flex-end', flexWrap: 'wrap', gap: 1 }}><Typography variant="body2" sx={{ fontWeight: 600, overflowWrap: 'anywhere' }}>{usuarioAtual.nome}</Typography>{usuarioAtual.admin && <Chip label="Administrador" size="small" variant="outlined" />}<Chip label={nomesPerfis[usuarioAtual.funcao] ?? usuarioAtual.funcao} size="small" sx={{ bgcolor: '#eee7ff' }} /><Button variant="outlined" onClick={onSair}>Sair</Button></Box>
      </Box>
      {erroPerfil && <Alert severity="warning" sx={{ mb: 2 }} action={<Button onClick={() => setTentativa(v => v + 1)}>Atualizar</Button>}>Não foi possível atualizar o perfil. As permissões continuam sendo verificadas pelo servidor.</Alert>}
      {demonstracao && <Alert severity="info" sx={{ mb: 3 }}>
        Demonstração de portfólio · dados fictícios. Comece pela Visão geral,
        consulte os Lotes e acompanhe a rastreabilidade no Histórico.
      </Alert>}
      <Suspense fallback={<LinearProgress aria-label="Carregando seção" />}>
        <Routes>
          <Route path="/" element={<VisaoGeral {...props} />} />
          <Route path="/medicamentos" element={<Itens key="medicamentos" {...props} grupo="medicamento" podeGerenciar={farmaceutico} />} />
          <Route path="/materiais" element={<Itens key="materiais" {...props} grupo="material" podeGerenciar={farmaceutico} />} />
          <Route path="/lotes" element={<Lotes {...props} podeGerenciar={farmaceutico} />} />
          <Route path="/entradas" element={<Movimentacoes key="entrada" {...props} usuarioId={usuarioAtual.id} tipo="entrada" permitido={farmaceutico} />} />
          <Route path="/saidas" element={<Movimentacoes key="saida" {...props} usuarioId={usuarioAtual.id} tipo="saida" permitido={podeSair} />} />
          <Route path="/historico" element={<Historico {...props} podeEstornar={farmaceutico} />} />
          <Route path="/cadastros/categorias" element={podeGerenciarCadastros ? <Cadastros key="categorias" {...props} tipo="categorias" /> : negado} />
          <Route path="/cadastros/locais-destino" element={podeGerenciarCadastros ? <Cadastros key="locais" {...props} tipo="locais-destino" /> : negado} />
          <Route path="/usuarios" element={usuarioAtual.admin ? <Usuarios {...props} usuarioId={usuarioAtual.id} /> : negado} />
          <Route path="*" element={<Alert severity="info">Página não encontrada. Use o menu para continuar.</Alert>} />
        </Routes>
      </Suspense>
      <Typography component="footer" color="text.secondary" sx={{ mt: 4, fontSize: '0.875rem' }}>
        Estoque hospitalar{demonstracao ? ' · Demonstração com dados fictícios' : ''}
      </Typography>
    </Box>
  </Box>
}
export default function App() {
  const [tokenAcesso, setTokenAcesso] = useState<string | null>(null)
  const [demonstracao, setDemonstracao] = useState<Awaited<ReturnType<typeof obterDemonstracao>>>(null)
  useEffect(() => {
    const controlador = new AbortController()
    const prazo = window.setTimeout(() => controlador.abort(), 15000)
    obterDemonstracao(controlador.signal).then(configuracao => {
      if (!controlador.signal.aborted) setDemonstracao(configuracao)
    }).catch(() => { /* O login convencional continua disponível. */ })
      .finally(() => window.clearTimeout(prazo))
    return () => { controlador.abort(); window.clearTimeout(prazo) }
  }, [])
  const encerrarSessao = useCallback(() => setTokenAcesso(null), [])
  return <ThemeProvider theme={tema}><CssBaseline /><BrowserRouter><Routes>
    <Route path="/login" element={tokenAcesso ? <Navigate to="/" replace /> : <Login onEntrar={setTokenAcesso} demonstracao={demonstracao} />} />
    <Route path="/criar-conta" element={
      tokenAcesso ? <Navigate to="/" replace /> : demonstracao ? <Navigate to="/login" replace /> : <Cadastro />
    } />
    <Route path="/aguardando-liberacao" element={tokenAcesso ? <Navigate to="/" replace /> : <AguardandoLiberacao />} />
    <Route path="/*" element={tokenAcesso ? <Layout key={tokenAcesso} tokenAcesso={tokenAcesso} onSair={encerrarSessao} demonstracao={demonstracao !== null} /> : <Navigate to="/login" replace />} />
  </Routes></BrowserRouter></ThemeProvider>
}
