# Changelog

Versão única do ecossistema em `backend-api/core/version.py`. Backoffice com versão própria
em `backoffice-desktop/package.json`.

## Worker de email e dependências — 2026-12-28

- **Worker de email: um timeout do Supabase já não rebenta o ciclo** (Sentry, 2026-12-25: `ReadTimeout` ao gravar o
  estado). O estado só é regravado quando há mensagens novas (antes eram até 5000 chaves a cada 30 s, ~2900
  escritas/dia) e o upsert em `app_state`, idempotente, repete uma vez depois de um timeout. Nada se perdia: o
  `_is_duplicate` evita registar duas vezes a mesma resposta.
- fastapi 0.168.5, python-multipart 0.0.37, supabase 2.34.3, reportlab 5.2, boto3 1.45.8; `requirements.lock`
  regenerado.
- pip-audit ignora a CVE-2026-137940 do Pillow 13.0.0 (ainda sem versão corrigida): só se explora com `ImageMath`,
  que a API não usa. Tirar a excepção quando sair o Pillow corrigido.

## Dependências — 2026-12-18

- **Sentry sem tokens nem dados pessoais.** As variáveis locais dos stack traces levavam para o Sentry o pedido
  inteiro: o `Authorization: Bearer` do backoffice, o IP e os emails dos formulários; o corpo, a query string e o
  cabeçalho `x-diomika-desktop` (o gate do instalador) iam também. Desligado (`include_local_variables`/
  `stack_frame_variables`, `data_collection` sem identidade, cookies, corpos, query strings, cabeçalhos de IP nem o
  gate). Teste `tests/test_sentry_privacidade.py`. Ver no Sentry se há eventos de pedidos do backoffice; havendo, apagá-los
  e rodar o `DIOMIKA_DESKTOP_GATE` e as sessões (runbook §7).
- sentry-sdk 2.25 → 3.1 (o init antigo rebentava: `transaction_style` e `send_default_pii` deixaram de existir; o
  código aceita as duas versões) e cryptography 50 → 51.
- Testes: pytest 8.3 → 9.2 e pytest-asyncio 0.26 → 1.5 (têm de subir juntos; saiu a fixture `event_loop` dos E2E,
  que a 1.x ignora). boto3 1.45.1 e starlette 1.11 no `requirements.lock`.
- uvicorn 0.57 → 0.58 (starlette 1.11.2 no lock).
- API: fastapi 0.165, uvicorn 0.54, pydantic 2.14, supabase 2.34, redis 8.2 (era 5.2; testado contra um Redis real:
  cache, versão do catálogo, rate limit e sessões revogáveis), cryptography 50.0.2 e outras menores; `requirements.lock`
  regenerado (Python 3.12). O httpx fica em 0.28.1: o supabase 2.34 exige `<0.29`. pytest-cov 7.1 nos testes.
- Loja: vue 3.5, supabase-js 2.120, vite 8.4.4, oxlint 1.98 (apanhou dois imports sem uso), npm-run-all2 9.1.
  Ficam onde estavam o posthog-js 1.417 e o vue-router 5.1: as versões novas gravam no navegador chaves que a política de
  cookies não lista (`__ph_opt_in_out_…_out_at`, `vue-router:scroll`) e o PostHog 1.461 deixou de enviar os web vitals
  nos testes. Actualizar só junto com a política de cookies.
- Backoffice: vue 3.5.47, vue-router 5.7, electron-updater 6.8.11, jszip 3.10.2, vite 8.4.4. O Electron 45 fica à parte.
- API (2.ª leva, a do Dependabot sem o httpx 0.29): fastapi 0.168.1, uvicorn 0.57, supabase 2.34.2, redis 8.2.1, boto3 1.45
  (traz o python-dateutil 4.0, só usado pelo botocore), reportlab 5.1.3, pyotp 2.12.5; locust 2.48 nos testes.
- Dependabot: deixa de propor o posthog-js e o vue-router da loja (até a política de cookies ser actualizada) e o
  httpx 0.29+ (o supabase não o aceita); as actualizações da imagem Docker passam a olhar para o `Dockerfile` da raiz
  (procurava em `deploy/`, onde já não há nenhum).

## Segurança e CI — 2026-11-18 a 2026-12-13

- Loja: DOMPurify 3.5.1 (GHSA-hrxw-jjj6-2g2j, chega pelo `posthog-js`).
- Security Scanning: ignora GHSA-fc5q-39xc-vjpf (picomatch, sem versão corrigida; só entra no build, não no que é servido).
- Espelho público: o backup da BD fica só como referência em `ops/workflows/` (sem segredos lá, falhava todos os dias).

## API — 2026-11-17

- Upload de fotos aceita até 15 MB (fotos de telemóvel davam HTTP 413 no backoffice); o servidor reduz a 1600 px antes
  de guardar. O resto da API mantém o limite de 2 MB por pedido.

## Loja, API e backoffice — 2026-11-14

- Cores com várias imagens (`imagens`, por ordem; `imagem` continua a ser a primeira). No backoffice o painel de cores
  aceita várias fotos por cor (miniaturas, «principal», remover). Migração `db/migrations/2026-11-14_cores_varias_imagens.sql`
  (aditiva, idempotente).
- Etiqueta Brother: passa a ser o modelo `.lbx` acertado pelo cliente no P-touch Editor, só com os dados de cada produto
  (legenda em 1 ou 2 linhas, EAN-13, QR da loja e do produto, «Made in …» em vez de «Fabricado em …»); sai a imagem única
  a 300 DPI da 1.5.11. Mensagem clara quando o `.lbx` está aberto noutra aplicação. A lista de produtos traz o `made_in`
  do modelo.
- Loja: o texto da cor passa de «Cor 12 — Azul Ciano» para «12 — Azul Ciano» (o nome acessível continua «Cor 12»).

## Loja — 2026-11-14

- Catálogo para imprimir: folhas A4 com 3 espaços iguais por página (só ao imprimir ou guardar em PDF; no site a página é a normal, com os modelos seguidos por categoria). O modelo com mais atributos, cores ou códigos de barras encolhe até caber no seu espaço; os códigos de barras passam à linha seguinte em vez de sair da folha. Sem página em branco no fim do PDF.

## Backoffice 1.5.13 — 2026-11-11

- «Quantidade mínima» passa a ser da categoria (formulário da categoria) e é também o passo do pedido: 12 → 12, 24, 36…. Sai o «Incremento» do formulário do modelo; a loja, a API e as encomendas internas seguem a categoria.

## Backoffice 1.5.12 — 2026-11-11

- Regional: em «Novo registo» escolhe-se a subcategoria (avental, luva, pega, pano, toalha, protetor) antes de abrir o formulário, como no Material de Cozinha.
- Formulário do modelo: as dimensões (Regional) aparecem; estavam escondidos por serem opcionais.

## Backoffice 1.5.11 — 2026-11-10
- Etiqueta: a etiqueta inteira é agora uma só imagem a 300 DPI do tamanho da área imprimível da fita de 29 mm (QR da loja, logo, legenda em uma ou duas linhas, EAN-13, QR do produto e «Fabricado em …»). Antes o logo saía quatro vezes maior e os QR cresciam com o link e saíam da fita.
- Modelos: campo «Incremento» (é também a quantidade mínima) em todas as famílias; vazio fica o da categoria. A loja, a API e as encomendas internas usam-no.
- Aviso de privacidade: o servidor é o Render (Frankfurt) e as cópias de segurança ficam 14 dias no GitHub.

## Backoffice 1.5.10 — 2026-11-10
- Etiquetas: o QR do produto leva o EAN (`?ean=`) e a loja abre já na dimensão da etiqueta, não na primeira.

## Backoffice 1.5.9 — 2026-11-10
- Etiquetas: saem sempre com o aspeto que o cliente acertou no P-touch Editor (QR da loja em cima, logo, «categoria - modelo - dimensão», EAN, QR do produto e «Fabricado em …»). Só os dados mudam.

## Backoffice 1.5.6 — 2026-11-09
- Modelo novo volta a pedir as cores: «Criar modelo» exige pelo menos uma cor com número e imagem. Os produtos (EAN) acrescentam-se depois, em Produtos.

## Backoffice 1.5.2 — 2026-11-06
- Formulários só com os campos obrigatórios e a descrição. Fabricante, cuidados, origem e outros extras escrevem-se na descrição.

## Backoffice 1.5.1 — 2026-11-03
- Formulários só com o obrigatório à vista; os opcionais ficam em «Mostrar campos opcionais (N)», valores mantidos.
- Categoria nova pede só nome, imagem e família. Textos de ajuda mais curtos.
- Lista de encomendas dava erro 500 (pedia a coluna `nome`, que não existe).

## Backoffice 1.5.0 — 2026-11-03
- Entra sem palavra-passe: `ADMIN_DESKTOP_AUTOLOGIN=1` + gate do instalador (ver runbook). API no Render (plano free);
  sem actualizações automáticas, instala-se à mão.

## Backoffice 1.4.0 — 2026-11-02 (auditoria total de 2026-10-28)
- Orçamentos: estado (Nova → Em análise → Proposta enviada → Ganho/Perdido/Arquivado), valor da proposta, nota interna,
  data da venda (poupada pela retenção), linhas com nome/medida/cor, origem do pedido, modelos de resposta
  «Proposta a particular» e «Confirmação de encomenda»; o alternar lida/não lida volta a funcionar (RP-06, RP-10, LEGAL-01).
- Modelo + cores + EAN gravam num só pedido atómico (API-08); vista «Conteúdo em falta» e avisos de resolução/proporção das fotos (RP-11).
- Electron 44.10.1 (SEG-10); origem da janela e `Host` do servidor local verificados (SEG-15); actualizações só se instalam com o
  manifesto assinado em Ed25519 (SEG-16). Migração `db/migrations/2026-11-03_quote_lifecycle.sql` antes do release.

## Backoffice 1.3.0 — 2026-10-23 (auditoria: [docs/auditoria-backoffice.md](docs/auditoria-backoffice.md))
- «Guardar» num produto publicado já não o tira da loja; «Publicar» já não o esconde durante a gravação.
- Mensagens, pedidos e encomendas actualizam-se sozinhos; listas não mostram dados antigos depois de editar.
- Abrir um modelo: 1 pedido (antes 2 vagas); gravar envia só as linhas alteradas.
- Pré-visualizações com miniaturas; respostas comprimidas; links externos só http(s)/mailto.
- API: auditoria fora do pedido, formulário agregado em paralelo com cores e EAN, opções em cache,
  sessões persistentes (Redis com AOF).

## [Por versionar] — 2026-10-22/23 (em produção: loja `f314882`, API `aa8a9b0`)

### Desempenho (medido em produção, telemóvel)
- LCP da página de produto nunca visitada 3,9 s → 1,0–1,7 s: *preload* da imagem principal no HTML
  pré-renderizado e detalhes dos 26 modelos pré-aquecidos em Redis no arranque e após escritas.
- CLS 0,9 → 0 (rodapé abaixo da dobra) e 0,15 → 0 nas categorias (barra de filtros sempre presente).
- Página inicial: imagem principal 435 KB → 22 KB; miniaturas 960 px para ecrãs 2–3×.
- Edge: timeouts (2 s/8 s) e última versão do catálogo conhecida — a loja continua a servir o
  catálogo com a API em baixo.

### Corrigido (auditoria de requisitos não funcionais)
- Formulários de contacto/orçamento, respostas e importação CSV bloqueavam o event loop (1 worker:
  a API inteira parava ~1 s por envio). I/O síncrono passou para `asyncio.to_thread`.
- Procura da conversa de cada resposta por email usava `LIKE` numa coluna `uuid` (falhava sempre).
- Estado do worker de email fora do volume: reprocessava ~100 emails a cada deploy.
- Resposta a cliente devolvia 500 depois de o email já ter saído (reenvio em duplicado).
- Página de produto com scroll horizontal a 320 px.

### Segurança e privacidade
- Sessões do backoffice: 7 dias no máximo e 12 h sem uso (antes 30 dias, sem inactividade).
- Login: 5 tentativas/min por IP. Regra de rate limiting na Cloudflare para os formulários.
- Nomes de filtro da query string validados antes de entrarem no caminho PostgREST.
- CSP limitada ao host Supabase do projecto; `Access-Control-Allow-Origin: *` retirado das páginas.
- A loja deixou de guardar nome/email/telefone no `localStorage` (e limpa o que versões antigas guardaram).

### Operação e observabilidade
- `/metrics` Prometheus (localhost + chave ops/admin); logs JSON com `service` e `env`;
  falhas antes engolidas passam a ser registadas; fila de logs esvaziada no SIGTERM.
- uvicorn com `--limit-concurrency`; logs do Docker com rotação; deploy limpa imagens e cache de
  build (disco 69 % → 57 %); `deploy-api.yml` corre o mesmo `remote_deploy.sh`.
- Tabelas `legacy_*` apagadas (dump guardado); pasta da VM limpa; imagens órfãs do Storage
  removidas com cópia local.
- CI falha se a cobertura de testes descer abaixo de 56 %.
- Passagem de contas: `deploy/set_vm_env.py` (segredos escritos escondidos, directamente na VM)
  e lista de passagem para o cliente.

## [2.5.0] — 2026-10-21 (preparação da entrega)

### Incidente corrigido (loja publicada a 2026-10-21)
- Os formulários de contacto e orçamento falhavam desde o deploy de 2026-10-13: a CSP do
  `functions/_middleware.js` bloqueava o Turnstile e a API recusava os pedidos sem token.
  O middleware usa agora a CSP de `_headers.production`; `verify_csp.py` falha se divergirem.

### Performance
- Miniaturas WebP de 480 px para listas e cartões (antes: fotos até 1500 px para 90 px no ecrã);
  `deploy/backfill_thumbnails.py` gera as das imagens existentes.
- Loja sem Supabase Realtime (era a query mais pesada da BD; supabase-js já não carrega em todas as visitas).
- API: envio de logs para o Axiom fora do event loop (bloqueava todos os pedidos e coincidia
  com 31 reinícios do worker numa semana); logs do httpx em WARNING; 1 worker uvicorn.
- Removido o framework genérico de sagas e a thread que o sondava a cada 10 s.
- `HEAD /health` responde 200 (o monitor de uptime recebia 405).

### Segurança e operação (2026-10-21)
- VM: SSH/RDP deixaram de estar abertos à internet; acesso só por IAP (`deploy/vm_access.py`).
- Identidade de deploy GitHub → GCP por Workload Identity Federation (sem chaves).
- Storage `product-images` público; URLs de imagem na BD passaram a públicos (backup em `backup.image_urls_20261021`).
- Trigger de variantes com `search_path` fixo (advisor de segurança do Supabase sem avisos).
- Backup diário inclui os utilizadores do backoffice; teste de restauro (`deploy/vm/restore_test.sh`) feito.
- Deploys substituem `backend-api/` por inteiro (antes ficavam módulos apagados na imagem).
- Formulários: autocomplete, `type=tel`, erros anunciados a leitores de ecrã.

### Corrigido
- CI voltou a verde: `Dockerfile` reposto (tinha sido apagado e partia o deploy da API), teste
  partido, gitleaks com permissões e sem upload de artefactos.
- Rotas do catálogo: `/categoriasX` deixou de contar como catálogo (comportamento anterior reposto).
- Uma família de produto nova precisa só da entrada em `CATEGORY_ATTRIBUTE_SCHEMAS` (antes dava
  `KeyError` sem um segundo registo manual).
- Vulnerabilidades altas do npm (DOMPurify, vue, source-map-js).

### Segurança e RGPD
- Emails mascarados em todos os logs (`j***@dominio`).
- Testes e2e deixaram de poder apontar para produção (precisam de `E2E_API_URL`).
- Removido `scripts/seed_database.py`, que escrevia na BD do `.env` (produção).
- Política de privacidade com responsável, subcontratantes, transferências e CNPD.
- Turnstile aceita `TURNSTILE_SECRET_KEY_PREVIOUS` durante a troca de widget.

### Email
- Respostas do backoffice com `Message-ID`, `In-Reply-To` e `References`: ficam no mesmo fio no
  email do cliente.

### Operação
- Workflow `deploy-api.yml` (manual, com recuo automático e acção de rollback).
- Backup diário inclui `admin_users.json`.
- SQL reunido em `db/` com índice; ficheiros legados separados.
- Lint do backoffice no CI.
- Minutos do Actions: uptime e release do backoffice só a pedido; artefactos 7 dias.
- Removido código morto (health runner e camada de exceções sem uso) e scripts sem uso;
  Makefile só com alvos reais.

### Documentação
- Novos: guia do cliente, runbook, adicionar família, estado final, ficha e migração de contas.
- Removidos documentos desactualizados ou inventados (`RELATORIO_TECNICO.md`, `INSTRUCOES.md`,
  `DISASTER_RECOVERY.md`, `GITHUB_ACTIONS_SECRETS.md`, `CACHE_INVALIDATION_INTEGRATION.md`).

## [2.4.0] — 2026-10-03
- Catálogo unificado (3 tabelas físicas para todas as famílias); tabelas antigas renomeadas `legacy_*`.
- Loja publicada pelo GitHub; páginas SEO pré-geradas; cache no edge por versão do catálogo.
- Backoffice 1.2.1 com actualização automática (Windows e Linux).
- Backup diário da BD na VM.
