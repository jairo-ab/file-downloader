# File Downloader

Aplicativo desktop para Windows para baixar videos e audios usando `yt-dlp`, com interface moderna em `PySide6`.

## Visao Geral
O File Downloader foi criado para simplificar o download de conteudos de plataformas suportadas pelo `yt-dlp`, com foco em:
- fluxo claro de validacao e download
- selecao de itens de playlist com checkbox
- configuracao persistente de pasta de destino
- experiencia desktop (Windows) com build para `.exe`

## Principais Funcionalidades
- Validacao de URL antes do download
- Visualizacao e selecao de itens de playlist
- Filtro por titulo na playlist
- Download de item unico ou multiplos itens selecionados
- Modo de audio (`bestaudio`) com fallback automatico sem conversao para MP3 quando `ffmpeg` nao estiver disponivel
- Persistencia da pasta de destino em `%APPDATA%`
- Pagina `Sobre` com informacoes do projeto

## Stack Tecnologica
- Python 3
- PySide6 (GUI)
- yt-dlp (download e metadados)
- threading (tarefas em background)
- PyInstaller (geracao de executavel)

## Requisitos
- Windows 10/11
- Python 3.10+
- pip

Recomendado para melhor compatibilidade:
- `ffmpeg` no PATH (para conversao/pos-processamento de audio)
- `Node.js` ou `Deno` no PATH (melhor suporte para extracao em alguns cenarios)

## Instalacao (Dev)
```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -3 -m pip install --upgrade pip
py -3 -m pip install -r requirements.txt
```

## Dependencias de Sistema (Opcional/Recomendado)
```powershell
winget install --id Gyan.FFmpeg -e
winget install --id OpenJS.NodeJS.LTS -e
```

Opcional (em vez de Node.js):
```powershell
winget install --id DenoLand.Deno -e
```

## Executar Aplicacao
```powershell
.\.venv\Scripts\python.exe src/main.py
```

## Gerar Executavel (.exe)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/build_exe.ps1
```

Saida esperada:
- `dist/file-downloader.exe`

## Estrutura do Projeto
```text
file-downloader/
  assets/
  downloads/
  logs/
  scripts/
    build_exe.ps1
  src/
    core/
      config.py
    services/
      downloader.py
    ui/
      main_window.py
    utils/
      validators.py
    main.py
  temp/
  tests/
  requirements.txt
```

## Persistencia de Configuracao
A pasta de destino escolhida pelo usuario e salva em:
- `%APPDATA%\FileDownloader\settings.json`

Padrao inicial:
- `%USERPROFILE%\Music\File Downloader`

## Fluxo de Uso
1. Informe a URL na aba `Fonte`
2. Clique em `Validar URL`
3. Se for playlist, va para a aba `Playlist` e marque os itens desejados
4. Clique em `Baixar`
5. Acompanhe o status e confira o resumo

## Licenca e Uso
Este projeto e disponibilizado de forma gratuita.

## Aviso Importante
Voce e responsavel por respeitar os termos de uso das plataformas e direitos autorais aplicaveis ao conteudo baixado.

## Autor
- Jairo Abreu
- Email: jairoabreeu@gmail.com
- GitHub: https://github.com/jairo-ab

## Publicar no GitHub (Passo a Passo)
Se ainda nao subiu este projeto:

```powershell
git init
git add .
git commit -m "feat: initial version of File Downloader"
git branch -M main
git remote add origin https://github.com/jairo-ab/file-downloader.git
git push -u origin main
```

Se o repositorio ja existe e o remoto ja esta configurado:
```powershell
git add .
git commit -m "docs: improve professional README"
git push
```
