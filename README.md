# MangueStack

**Todo o ecossistema de tecnologia do Recife, num só lugar.**

A MangueStack reúne as empresas de tecnologia da cidade e os dados abertos sobre elas num hub gratuito, para quem quer **conhecer, aprender, descobrir e se conectar**: quem está chegando no setor, quem já trabalha nele, recrutadores, estudantes e universidades.

Feito no Recife, para o Recife. Projeto independente: usa dados públicos e oficiais, mas não fala em nome do Porto Digital nem da Prefeitura do Recife.

## Status

| Fase | O que entrega | Situação |
|---|---|---|
| **0 · Propósito e identidade** | Propósito, público, princípios, nome, identidade visual e sistema de movimento | Concluída |
| **1 · Conhecer e conectar** | Pipeline de dados sem dados pessoais, diretório pesquisável de empresas, página oficial e LinkedIn das empresas | Em validação |
| 2 · Descobrir | Vagas abertas a partir das páginas de carreira das empresas | Planejada |
| 3 · Aprender | Painel do mercado: crescimento do setor, áreas e bairros | Planejada |

Cada fase começa com uma proposta em [`docs/propostas/`](docs/propostas/), revisada antes de qualquer código, seguindo o ciclo **inovar → planejar → melhorar → consolidar**.

## Princípios

1. **Empresas, nunca pessoas.** Nada de CPF, nome de pessoa física, endereço residencial ou perfil pessoal. Só se guarda e se publica o que será exibido: colunas com dados pessoais são descartadas na leitura e nunca vão para disco, git ou site.
2. **Todo dado tem fonte.** Cada número mostra de onde veio e quando foi atualizado. Estimativa é chamada de estimativa.
3. **Custo zero para operar e para usar.** Site estático no Cloudflare Pages, atualização automática pelo GitHub Actions.
4. **Nenhum dado no git.** O repositório guarda código e documentação. Os dados são gerados e publicados pelo pipeline.
5. **Independência.** Nome e identidade próprios, sem sugerir vínculo oficial.

## Como rodar o site

Requer Node 22 ou mais novo.

```bash
cd web
npm install
npm run dev          # site em modo de desenvolvimento
npm run verificar    # lint, checagem de tipos, testes e build (o mesmo que o CI roda)
```

As cores e medidas vêm do Figma: estão exportadas em [`design/tokens.figma.json`](design/tokens.figma.json) e o comando `npm run tokens` gera o CSS (o `dev` e o `build` já fazem isso sozinhos).

## Como rodar o pipeline de dados

Requer Python 3.12 ou mais novo.

```bash
cd etl
python -m venv .venv
.venv/bin/pip install -e ".[dev]"      # no Windows: .venv\Scripts\pip
export PORTO_DIGITAL_CHAVE=...           # chave pública do diretório de embarcadas
.venv/bin/manguestack-etl                # gera web/public/data
.venv/bin/pytest
```

## Publicação

O workflow [`publicar.yml`](.github/workflows/publicar.yml) roda toda segunda às 6h (horário de Brasília), a cada mudança na `main` e sob demanda. Ele coleta os dados, constrói o site e publica no Cloudflare Pages. Se a coleta falhar, nada é publicado: o site continua com a última versão boa e o GitHub avisa por e-mail.

Travas que bloqueiam a publicação:

- dado pessoal encontrado nos arquivos;
- o diretório do Porto Digital cai mais de 10%;
- **mais de 15% das empresas mudariam de uma vez** (entrada, saída, links ou selo). Se a mudança for esperada, rode o workflow à mão pela aba Actions marcando **"Aceitar mudanças grandes"**, que desliga esse limite só naquela execução.

Na execução semanal e na manual, qualquer trava, falha ou aviso da autocorreção é reunido na issue **"Exceções da semana"**: uma issue só, que recebe um comentário por execução. Sem nada a relatar, nenhuma issue é aberta.

Na execução semanal (e na manual), antes de coletar, a **curadoria automática** procura LinkedIn, página de vagas e CNPJ no site oficial das empresas e decide cada campo sozinha, sem revisão humana ([Proposta 002](docs/propostas/002-pipeline-autonomo-e-novidades.md)). O que ela aprova vai para `curadoria/automatica.yaml` num commit do `github-actions[bot]` e sai na publicação da mesma execução. Na dúvida, o campo é omitido e procurado de novo na semana seguinte. Detalhes em [`curadoria/README.md`](curadoria/README.md#curadoria-automática).

Segredos do repositório (Settings → Secrets and variables → Actions):

| Segredo | O que é |
|---|---|
| `PORTO_DIGITAL_CHAVE` | Chave pública do diretório de embarcadas |
| `CLOUDFLARE_API_TOKEN` | Token com permissão só de Cloudflare Pages: Edit |
| `CLOUDFLARE_ACCOUNT_ID` | Identificador da conta no Cloudflare |
| `REGISTRO_SEGREDO` | Texto longo e aleatório que gera os códigos irreversíveis dos CNPJs recusados das empresas registradas. Sem ele, a coleta de registradas fica parada e a issue "Exceções da semana" avisa |

A variável `RAMO_PUBLICACAO` define o endereço: sem ela, o site vai para a prévia protegida `validacao.manguestack.pages.dev`; com `main`, para `manguestack.pages.dev`.

Os cabeçalhos de segurança e de cache ficam em [`web/public/_headers`](web/public/_headers).

## O que há de novo

A página [`/novidades`](https://manguestack.pages.dev/novidades) junta duas trilhas, geradas sem trabalho manual:

- **Dados:** a cada publicação, o pipeline compara as empresas com as publicadas antes e acrescenta a semana a `data/novidades.json`, que fica só no site (nunca no git). Chegadas ao diretório do Porto Digital, selos de verificada, páginas de vagas e LinkedIn novos citam as empresas pelo nome; empresas registradas e saídas aparecem só como número.
- **Site:** no build, o script `web/scripts/novidades-site.mjs` lê do git os commits `feat(web): …` e `feat(dados): …`. O título do commit vira a frase publicada, então escreva-o pensando em quem visita o site. Um commit com `[interno]` no título fica de fora. Entregas anteriores a essa convenção estão em `web/novidades-manuais.json`.

## Visibilidade

- **Páginas de compartilhamento:** depois do build, `web/scripts/paginas-estaticas.mjs` gera uma página por empresa (`/empresas/<id>`) com título, descrição e imagem próprios, para o LinkedIn, o WhatsApp e os buscadores mostrarem a empresa, e não o título genérico. As imagens (1200 x 627) são desenhadas pelo pipeline em `data/og/`, sem serviço pago.
- **Post da semana:** quando a publicação tem novidades, o resumo da execução no GitHub Actions traz um post pronto para o LinkedIn, com as páginas de empresa para marcar (só empresas, nunca pessoas) e o link com parâmetros de campanha. A imagem fica no artefato **post-da-semana**. A publicação no LinkedIn é manual.
- **Selo "Estamos no MangueStack":** a página de cada empresa, em "Esta é a sua empresa?", oferece o código do selo com link para o perfil. O selo não diz "verificada" nem "parceira".
- **Não citar:** uma empresa que pedir para não aparecer pelo nome nas novidades e no post recebe `citar: false` em `curadoria/empresas.yaml`. Ela continua no diretório.

## O que há aqui

| Caminho | Conteúdo |
|---|---|
| [`web/`](web/) | O site: React, Vite e TypeScript em modo estrito |
| [`etl/`](etl/) | Pipeline de dados: coleta, transformação e salvaguardas de privacidade |
| [`design/tokens.figma.json`](design/tokens.figma.json) | Cores (claro e escuro) e medidas exportadas do Figma |
| [`docs/propostas/`](docs/propostas/) | Propostas de cada fase, revisadas antes do código |
| [`docs/auditorias/`](docs/auditorias/) | Auditorias técnicas, como a das fontes de dados |
| [`docs/propostas/000-fase-0-proposito.md`](docs/propostas/000-fase-0-proposito.md) | Proposta e decisões da Fase 0 |
| [`docs/propostas/002-pipeline-autonomo-e-novidades.md`](docs/propostas/002-pipeline-autonomo-e-novidades.md) | Proposta do pipeline autônomo, da aba "O que há de novo" e do crédito às empresas |
| [`docs/propostas/003-empresas-registradas.md`](docs/propostas/003-empresas-registradas.md) | Proposta das empresas registradas, além do Porto Digital |
| [`prototipos/manguestack-movimento.html`](prototipos/manguestack-movimento.html) | Protótipo da home com o sistema de movimento "a ponte se constrói" |
| [`prototipos/estudo-logo.html`](prototipos/estudo-logo.html) | Estudo isolado das três transições do logo |
| [`assets/creditos.json`](assets/creditos.json) | Autores, licenças e regras de uso das fotos |

Os protótipos usam GSAP, ScrollTrigger e Lenis, carregados de CDN. Para abrir localmente, sirva a pasta `prototipos/` com qualquer servidor estático, por exemplo:

```bash
python -m http.server 5173 --directory prototipos
```

## Identidade

- **Símbolo:** a ponte sobre a maré, com a linha dourada do sol no Capibaribe.
- **Cores:** inspiradas no casario do Recife Antigo (areia, verde-mangue, azul-maré, terracota e ocre), com tema claro e escuro.
- **Tipografia:** Bricolage Grotesque nos títulos e Inter nos textos.
- **Movimento:** o logo é a única assinatura. A abertura constrói o símbolo, e cada peça dele (quadrado, arco e maré) revela uma foto real do Recife.

## Créditos e licenças

O código e a documentação estão sob a [licença MIT](LICENSE).

As fotos em `prototipos/img/` **não** estão sob a licença MIT. Elas vêm do Wikimedia Commons, cada uma com a licença do seu autor (CC0 ou CC BY), listadas em [`assets/creditos.json`](assets/creditos.json) e indicadas junto de cada imagem no site.

Dados: [Portal de Dados Abertos do Recife](https://dados.recife.pe.gov.br).
