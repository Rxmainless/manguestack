# MangueStack · Proposta 001 — Fase 1: conhecer e conectar

> Status: **em revisão** · Ciclo: inovar → planejar → melhorar → consolidar
> Depende de: [Proposta 000](000-fase-0-proposito.md)

## 1. Objetivo

Colocar no ar a primeira versão útil da MangueStack, rodando sozinha e sem expor dados pessoais:

- **Conhecer:** diretório pesquisável das empresas embarcadas, por nome, área e bairro.
- **Conectar:** página de cada empresa com site oficial e LinkedIn **da empresa**.
- **Home:** o protótipo aprovado na Fase 0, convertido para o projeto real.
- **Pipeline autônomo:** atualização semanal pelo GitHub Actions e publicação direta no Cloudflare Pages, sem nenhum dado no git.

## 2. O que vem do dash-digital

O código antigo não é copiado de uma vez. Cada arquivo foi avaliado e recebe uma de três decisões:

- **Trazer:** entra como está, com ajustes mínimos de nome.
- **Adaptar:** a ideia e parte do código ficam, mas o arquivo muda para seguir os princípios.
- **Descartar:** não entra.

### 2.1 Pipeline de dados (`etl/`)

| Arquivo antigo | Decisão | O que muda e por quê |
|---|---|---|
| `extract.py` (Prefeitura) | **Adaptar** | Sai o download do CSV de 124 MB com todas as colunas. Entra a API de consulta do portal, pedindo só `cnpj`, `cnae`, `nome_bairro` e `data_abertura_empresa`, filtrando pelos códigos CNAE de TI e paginando de 500 em 500. Ficam o tratamento de erro por tipo (timeout, conexão, HTTP) e as mensagens claras. Entram novas tentativas com espera crescente. |
| `extract_embarcadas.py` (diretório) | **Adaptar** | Sai o `select=*`. Entra uma lista fixa de colunas (`id, name, logo, description, primary_area, secondary_area, company_type`). Os registros passam a ser ordenados por `id`, o que acaba com os diffs falsos da ordem aleatória. A chave sai do código e vira variável de ambiente. Entram novas tentativas. |
| `transform.py` | **Adaptar** | Ficam `normalizar_bairro`, `filtrar_empresas_tech`, `remover_duplicatas`, `marcar_polo_porto_digital` e `agregar_por_bairro`, que estão corretos e testados. **Sai a gravação das linhas completas** (a origem do vazamento). A saída passa a ser só agregados: total, total no polo, contagem por bairro e série de aberturas por ano. |
| `transform_embarcadas.py` | **Trazer** | `limpar_registros` e `agregar_por_area` entram quase iguais. Ganha a junção com a curadoria (seção 4). |
| `pipeline.py` | **Adaptar** | A orquestração fica. Sai a cópia para `frontend/public/data` e o commit. Os arquivos são gerados direto na pasta de build. |
| `limpar_snapshots_antigos` | **Descartar** | Os dados brutos não são mais guardados: vivem só na memória do runner, que é apagado ao fim de cada execução. |
| `tests/test_transform*.py` (15 testes) | **Trazer e ampliar** | Os 15 testes entram, com dados de exemplo **fictícios** no lugar do CNPJ real usado hoje. Entram testes novos para a lista de colunas permitidas e para a checagem de dados pessoais. |
| — | **Novo:** `checagem_privacidade.py` | Antes de publicar, varre todos os arquivos gerados procurando padrões de CPF, e-mail, telefone e campos fora da lista permitida. Se achar qualquer um, **o pipeline falha e nada é publicado**. |

### 2.2 Site (`frontend/`)

| Arquivo antigo | Decisão | O que muda e por quê |
|---|---|---|
| `hooks/useFetchJSON.ts` | **Trazer** | Carregamento com cancelamento e estados de erro. Já está bom. |
| `components/Skeleton.tsx` | **Trazer** | Estados de carregamento. Ganha as cores do Figma. |
| `components/AnimatedNumber.tsx` | **Trazer** | Contagem de números que já respeita "reduzir movimento". |
| `theme/*` e `ThemeToggle.tsx` | **Adaptar** | A lógica fica. A chave muda para `ms-theme`, o acesso ao `localStorage` ganha proteção contra falha e as cores vêm das variáveis do Figma. |
| `EmbarcadasDirectory.tsx` | **Adaptar** | Vira o diretório principal: busca por nome, área e bairro, card de empresa com link para a página dela. |
| `PageFooter.tsx` | **Adaptar** | Ganha os créditos das fotos e o aviso de projeto independente. |
| `App.tsx`, `index.css` | **Reescrever** | Identidade nova (Fase 0) e rotas novas. |
| `SectionNav.tsx` | **Descartar** | A navegação da home nova é outra. |
| `HeroStats.tsx`, `EmpresasSummary.tsx` | **Descartar** | Eram os blocos de números da home antiga. `EmpresasSummary` baixava o arquivo com os CPFs. |
| `AreaChart.tsx`, `BairroChart.tsx` | **Guardar para a Fase 3** | Gráficos de área e bairro servem ao painel do mercado, não à home. Ficam fora da Fase 1. |
| `vite.config.ts` (Recharts em pedaço separado) | **Guardar para a Fase 3** | Só faz sentido quando os gráficos voltarem. |

### 2.3 Infraestrutura

| Arquivo antigo | Decisão | O que muda e por quê |
|---|---|---|
| `.github/workflows/ci.yml` | **Adaptar** | Fica lint, build e testes. Entra a checagem de privacidade. |
| `.github/workflows/etl-refresh.yml` | **Reescrever** | Sai o commit com `[skip ci]`, que travava o deploy. Entra: pipeline → checagem de privacidade → build → `wrangler pages deploy`. Ganha controle de concorrência e roda toda semana. |
| `hero_stats.json` (números institucionais) | **Adaptar** | Continua manual, porque vem dos relatórios do Porto Digital, mas ganha fonte, data de verificação e aviso quando passar de 6 meses sem revisão. |
| `data/processed/`, `frontend/public/data/` | **Descartar** | Dados nunca mais entram no git. O `.gitignore` já bloqueia. |
| Histórico de commits | **Descartar** | O repositório novo começa limpo. |

## 3. Como vai funcionar

```
GitHub Actions (toda segunda e manualmente)
  1. extrair  → API da Prefeitura (só 4 colunas) + diretório do Porto Digital (só 7 colunas)
  2. transformar → agregados, diretório limpo e junção com a curadoria
  3. checagem de privacidade → falha e para tudo se encontrar dado pessoal
  4. build do site (React + Vite)
  5. wrangler pages deploy → Cloudflare Pages
```

- **Nada é commitado** pelo pipeline. O repositório só muda quando uma pessoa muda o código.
- **Segredos** (configurados por você no GitHub): `CLOUDFLARE_API_TOKEN`, com permissão só de Pages, e `CLOUDFLARE_ACCOUNT_ID`.
- **Custo:** zero. O repositório privado tem cota de Actions de sobra para cerca de 2 minutos por semana.

## 4. Curadoria das empresas

O diretório do Porto Digital não traz site nem LinkedIn. Esses dados vêm de um arquivo revisado à mão, `curadoria/empresas.yaml`:

```yaml
- id: 123                      # id no diretório do Porto Digital
  site: https://empresa.com.br
  linkedin: https://www.linkedin.com/company/empresa
  pagina_de_vagas: https://empresa.com.br/carreiras   # usada na Fase 2
```

Regras checadas automaticamente pelo pipeline:
- O LinkedIn precisa ser uma página de empresa (`/company/`). **Um endereço de perfil pessoal (`/in/`) faz o pipeline falhar.**
- Todos os links precisam começar com `https://`.
- Empresa sem curadoria aparece normalmente, só sem os links.

A curadoria começa pequena (por exemplo, 20 empresas) e cresce aos poucos.

## 5. Páginas da Fase 1

| Página | Conteúdo |
|---|---|
| **Home** (`/`) | O protótipo aprovado: abertura do logo, manifesto, sequência das três peças, origem e os quatro caminhos. "Conhecer" e "Conectar" passam a levar ao diretório. "Aprender" e "Descobrir" mostram "em breve". |
| **Empresas** (`/empresas`) | Busca por nome, filtros por área e bairro, contagem de resultados e cards. |
| **Empresa** (`/empresas/:id`) | Nome, logo, descrição, área, tipo e, quando houver curadoria, site e LinkedIn da empresa. |

## 6. Ordem de execução

Cada etapa vira uma branch e um PR para você revisar antes de entrar:

1. **Base do projeto:** React + Vite, tokens do Figma, tema, componentes trazidos e CI.
2. **Pipeline sem dados pessoais:** extração enxuta, transformação, checagem de privacidade e testes.
3. **Home:** conversão do protótipo para componentes.
4. **Diretório e página da empresa,** com a curadoria inicial.
5. **Deploy autônomo:** workflow semanal com `wrangler pages deploy` e o projeto novo no Cloudflare.

## 7. Critérios de aceitação

- [ ] O pipeline roda sozinho toda semana e publica o site sem nenhum commit de dados.
- [ ] Nenhum arquivo publicado contém CPF, nome de pessoa física, endereço, e-mail ou telefone (verificado pela checagem automática e por teste).
- [ ] A extração pede só as colunas da lista permitida, nas duas fontes.
- [ ] Os testes trazidos do dash-digital passam, com dados fictícios, junto com os testes novos.
- [ ] O diretório busca por nome, área e bairro, e funciona no celular.
- [ ] A página da empresa nunca mostra link de perfil pessoal.
- [ ] A home segue o sistema de movimento da Fase 0 e respeita "reduzir movimento".
- [ ] Todo número mostra fonte e data.

## 8. Fora do escopo

- Vagas (Fase 2) e painel do mercado com gráficos (Fase 3).
- Domínio próprio (pode entrar depois; começamos no endereço gratuito `*.pages.dev`).
- Cadastro de usuários ou qualquer coleta de dados de quem visita.

## 9. Decisões que preciso de você

1. **Fonte das embarcadas:** seguir lendo o diretório público do Porto Digital, com a lista fixa de colunas, enquanto não houver um canal oficial. (Recomendado.)
2. **Tecnologia do site:** manter React + Vite, como no dash-digital, somando GSAP e Lenis para o movimento. (Recomendado.)
3. **Cloudflare:** você cria o projeto e o token com permissão só de Pages e cadastra os dois segredos no GitHub. Eu não manuseio credenciais.
4. **Curadoria inicial:** quais empresas entram primeiro, ou se eu proponho uma lista de 20 para você revisar.
