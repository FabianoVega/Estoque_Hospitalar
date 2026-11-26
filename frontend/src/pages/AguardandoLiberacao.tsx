import { Link as RouterLink } from 'react-router'
import { Box, Button, Paper, Typography } from '@mui/material'
import HourglassEmptyOutlined from '@mui/icons-material/HourglassEmptyOutlined'
export default function AguardandoLiberacao() {
  return <Box component="main" sx={{ minHeight: '100dvh', display: 'grid', placeItems: 'center', p: 2 }}>
    <Paper variant="outlined" sx={{ p: { xs: 3, sm: 5 }, maxWidth: 520, textAlign: 'center' }}>
      <Box sx={{ display: 'inline-flex', p: 2, bgcolor: '#fff3d5', borderRadius: 3, mb: 3 }}><HourglassEmptyOutlined sx={{ fontSize: 36 }} /></Box>
      <Typography component="h1" variant="h4" sx={{ fontWeight: 750 }}>Aguarde a liberação</Typography>
      <Typography color="text.secondary" sx={{ mt: 2 }}>Sua conta ainda não tem acesso ao estoque. Um administrador precisa liberar o acesso e definir seu perfil.</Typography>
      <Typography sx={{ mt: 2, mb: 3 }}>Se você já utilizava o sistema, procure o administrador para conferir sua situação.</Typography>
      <Button variant="contained" component={RouterLink} to="/login">Voltar ao login</Button>
    </Paper>
  </Box>
}
