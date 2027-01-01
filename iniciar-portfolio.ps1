# Execute na pasta do projeto, com o Docker Desktop iniciado.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Instale e inicie o Docker Desktop antes de abrir a demonstração.'
}
docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Inicie o Docker Desktop e execute novamente.' }

$configuracaoPortfolio = Join-Path $PSScriptRoot '.env.portfolio'
if (-not (Test-Path -LiteralPath $configuracaoPortfolio)) {
    $geradorPortfolio = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $linhasPortfolio = foreach ($nomePortfolio in @(
            'PORTFOLIO_SENHA_BANCO', 'PORTFOLIO_SENHA_APP',
            'PORTFOLIO_SENHA_EQUIPE', 'PORTFOLIO_CHAVE_JWT'
        )) {
            $bytesPortfolio = New-Object byte[] 36
            $geradorPortfolio.GetBytes($bytesPortfolio)
            $valorPortfolio = [Convert]::ToBase64String($bytesPortfolio).Replace('+', '-').Replace('/', '_')
            "$nomePortfolio=$valorPortfolio"
        }
        [System.IO.File]::WriteAllLines($configuracaoPortfolio, $linhasPortfolio)
    } finally { $geradorPortfolio.Dispose() }
    Write-Host 'Configuração local criada em .env.portfolio. Mantenha esse arquivo privado.'
}

docker compose --env-file .env.portfolio -f compose.portfolio.yaml up --build -d --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw 'A demonstração não iniciou. Confira os logs do Compose de portfólio.' }
Write-Host 'Demonstração disponível em http://localhost:8088 — use Explorar demonstração.'
