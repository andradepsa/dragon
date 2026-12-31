# Dragon History — identificação de quem fez / onde está tudo

**Responsável por este trabalho: andradepsageral@gmail.com** (esta conta Muse da equipe).
Ordem de Paulo, 2026-12-31 ~18:13 -03: identificação nos relatórios para as outras
IAs saberem quem fez, onde está o vigia e onde mexer.

## Contas — não confundir
- **andradepsageral@gmail.com** — esta conta: fez o Dragon History (extração,
  JSON, central, identificador, PDF, cadastro, vigia MacTutor, correções).
  Cloudflare dela: Workers dragonfly-envio/buffer/vigia-andradepsageral.
- **Andrade PSA** — conta Cloudflare do Paulo: só endereço fácil fly10.pages.dev
  e d-fly.pages.dev (proxy leve). Não é onde o Dragon History foi feito.
- **andradepsa (GitHub)** — conta do Paulo: repo `andradepsa/dragon`, Pages
  perene https://andradepsa.github.io/dragon/ .

## Onde está cada coisa (máquina desta conta)
- Relatórios/histórico: `~/workspace/mactutor/erros-corrigidos.md` (erros+provas),
  `~/workspace/mactutor/registro.md` (cronologia), este arquivo.
- Repo local: `~/workspace/mactutor/dragon-repo/` — `modelo/` (páginas +
  `dragon-pdf.js` gerador central de PDF), `build/` (producao, extrair_json,
  gerar_central, montar_site, patch_site com travas, codigos.json,
  adicionar_novos, preparar_pdfs_historicos), `novos/` + `cadastro/` (cadastro fácil).
- **Vigia MacTutor (novidade/qualidade/histórico):**
  `dragon-repo/build/vigia_mactutor.py` — TODAS categorias (41 seções + nova),
  scan ZIP/pasta/sitemap/crawl, novo/atualizado/repetido/barrado, qualidade
  tipo papers, autocorreção 3 tentativas, estado/histórico/alerta com .bak,
  `--health`/`--auditoria`; testes `build/test_vigia_mactutor.py`; workflow
  `.github/workflows/vigia.yml` pronto local, ligar só após correções atuais;
  Vigia Central etapa 8 só Dragon History LIGADA 2026-12-31 19:01 -03 (Paulo revogou separado), lê `vigia-status.json`/histórico.
- **Vigia Central Cloudflare (conta andradepsageral@gmail.com; várias contas: Andrade PSA só fly10/d-fly, andradepsa é GitHub):**
  `~/workspace/dragonfly/vigia-nuvem/` (worker-vigia.js etapa 8 Dragon History, deploy.py, registro.md — onde mexer);
  status https://dragonfly-vigia-andradepsageral.andradepsageral.workers.dev/status (200 ok:true etapas 1-8 em 2026-12-31 19:01)
- Modelo PDF aprovado: `~/workspace/mactutor/modelo-pdf/` (Euler/Kepler +
  `botao/dragon-pdf.js`, cópia idêntica em `dragon-repo/modelo/`).
- Fonte: `~/workspace/mactutor/MacTutor 2025.zip` (Archive.org mac-tutor-2025).

## Onde mexer
- PDF de todas as páginas: só `modelo/dragon-pdf.js` (programinha central).
- Página central/categorias/THIS LINK: `modelo/central.html` + `build/gerar_central.py`.
- Extração/dados: `build/extrair_json.py` + `build/producao.py` (rebuild).
- Publicar rápido sem baixar ZIP: workflow quick patch; build completo só p/ dado novo.
- Antes de subir: verificação (`patch_site.py` travas) — só sobe aprovado;
  depois prova ao vivo clicando e auditoria final. Histórico em tudo.

Assinatura: andradepsageral@gmail.com — 2026-12-31. Ganho R$ 0.

## Atualização auditoria/cadastro (2026-12-31, andradepsageral@gmail.com)
- Organograma/índice de onde mexer: `ORGANOGRAMA.md` neste repo; README aponta.
- Cadastro fácil corrigido local: `build/adicionar_novos.py` valida
  (duplicado/inválido/THIS LINK), code Dragonfly no índice com categories,
  copia p/ vol-01, histórico assinado; `pages.yml` chama no build completo;
  telinha `cadastro/index.html` com 41 seções + links/images. Ressalva:
  code de novo pendente de registro real no dgfly (`registrar_codigos.py`).
- Chronological é item real (jump-links), fora do mapa de categorias em
  `build/gerar_central.py`; categoria lê campo `categories` do índice.
- Vigia: registro de conta/local em `IDENTIFICACAO.md` acima e no status do
  vigia; não presumir conta Andrade PSA.
