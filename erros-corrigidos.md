# Erros corrigidos

## 2026-12-31 - Travamento da fila de publicacao (Pages/patch)

Causa: commit so de `novos/`/`novos-img/` disparava o Pages completo antes de o vigia registrar o identifier no dgfly; o build reprovava no assert `sem cadastro dgfly` (build/identificador.py) depois de baixar o ZIP, e runs antigos na fila (concurrency `cancel-in-progress: false`) bloqueavam/cancelavam o patch.

Correcao na origem:
- `.github/workflows/pages.yml` (370a6ba): `paths-ignore: ['novos/**', 'novos-img/**', 'delta/**', 'erros-corrigidos.md']` no push para main e `concurrency.cancel-in-progress: true`. Publicacao continua pelo vigia + patch manual.
- `.github/workflows/patch.yml` (19ecf4a): `concurrency.cancel-in-progress: true` (grupo `pages`), run novo cancela o antigo.
- `build/identificador.py` (3a4a614): pagina manual ainda sem identifier registrado nao reprova mais; imprime `AVISO identifier ainda nao registrado pelo vigia, pulando sem travar: <id>`, pula o item e segue a fila. A pagina entra quando o vigia registrar.

Teste: patch run #22 (53078774976) verde em 1m46s apos a trava; paginas provadas ao vivo: Paulo Sergio de Andrade Dragonfly-lIzL2fo5bXUg, Ubiratan D'Ambrosio Dragonfly-wl55pRN4eGFr, Julio Cesar de Mello e Souza (Malba Tahan) Dragonfly-MumjEziZfBYD.

Assinado: andradepsageral@gmail.com
