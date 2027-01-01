# Execute na pasta do projeto, com o Docker Desktop iniciado.
param([switch]$RotacionarEquipe)

$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw 'Instale e inicie o Docker Desktop antes de abrir a demonstração.'
}
docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Inicie o Docker Desktop e execute novamente.' }

function Novo-SegredoPortfolio {
    param([System.Security.Cryptography.RandomNumberGenerator]$Gerador)

    $bytesPortfolio = New-Object byte[] 36
    $Gerador.GetBytes($bytesPortfolio)
    return [Convert]::ToBase64String($bytesPortfolio).Replace('+', '-').Replace('/', '_')
}

$configuracaoPortfolio = Join-Path $PSScriptRoot '.env.portfolio'
$existePortfolio = Test-Path -LiteralPath $configuracaoPortfolio -PathType Leaf
if (-not $existePortfolio -or $RotacionarEquipe) {
    $geradorPortfolio = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $temporarioPortfolio = Join-Path $PSScriptRoot ('.env.portfolio.' + [Guid]::NewGuid().ToString('N'))
    try {
        if (-not $existePortfolio) {
            $linhasPortfolio = foreach ($nomePortfolio in @(
                'PORTFOLIO_SENHA_BANCO', 'PORTFOLIO_SENHA_APP',
                'PORTFOLIO_SENHA_EQUIPE', 'PORTFOLIO_CHAVE_JWT'
            )) {
                "$nomePortfolio=$(Novo-SegredoPortfolio $geradorPortfolio)"
            }
        } else {
            $variaveisRotacaoPortfolio = @('PORTFOLIO_SENHA_EQUIPE', 'PORTFOLIO_CHAVE_JWT')
            $linhasAtuaisPortfolio = Get-Content -LiteralPath $configuracaoPortfolio
            foreach ($nomePortfolio in $variaveisRotacaoPortfolio) {
                if (@($linhasAtuaisPortfolio | Where-Object { $_ -like "$nomePortfolio=*" }).Count -ne 1) {
                    throw 'Confira as variáveis de equipe e de JWT em .env.portfolio antes de renovar.'
                }
            }
            $linhasPortfolio = foreach ($linhaPortfolio in $linhasAtuaisPortfolio) {
                $nomePortfolio = ($linhaPortfolio -split '=', 2)[0]
                if ($nomePortfolio -in $variaveisRotacaoPortfolio) {
                    "$nomePortfolio=$(Novo-SegredoPortfolio $geradorPortfolio)"
                } else {
                    $linhaPortfolio
                }
            }
        }

        [System.IO.File]::WriteAllLines($temporarioPortfolio, [string[]]$linhasPortfolio)
        Move-Item -LiteralPath $temporarioPortfolio -Destination $configuracaoPortfolio -Force
    } finally {
        $geradorPortfolio.Dispose()
        if (Test-Path -LiteralPath $temporarioPortfolio -PathType Leaf) {
            Remove-Item -LiteralPath $temporarioPortfolio
        }
    }
}

docker compose --env-file .env.portfolio -f compose.portfolio.yaml up --build -d --wait --wait-timeout 180
if ($LASTEXITCODE -ne 0) { throw 'A demonstração não iniciou. Confira os logs do Compose de portfólio.' }
if ($RotacionarEquipe) {
    Write-Host 'Senha de equipe aplicada e sessões anteriores invalidadas.'
}
Write-Host 'Demonstração disponível em http://localhost:8088 — use Explorar demonstração.'
