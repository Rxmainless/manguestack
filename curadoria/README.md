# Curadoria

`empresas.yaml` completa o diretório do Porto Digital com o que ele não traz: CNPJ, site, LinkedIn da empresa e página de vagas. Cada mudança entra por PR, e a CI recusa o arquivo se alguma regra for quebrada.

## Formato

```yaml
- id: 123
  cnpj: "00.000.000/0001-00"
  site: https://empresa.com.br
  linkedin: https://www.linkedin.com/company/empresa
  pagina_de_vagas: https://empresa.com.br/carreiras

- id: md-001
  nome: Empresa fora do diretório
  area_principal: Educação
  area_secundaria: Inteligência Artificial
  tipo: Startup
  descricao: O que a empresa faz, em uma ou duas frases.
  site: https://empresa.com.br
```

| Campo | Quando usar |
|---|---|
| `id` | Número da empresa no diretório do Porto Digital, ou `md-001`, `md-002`… para quem não está nele |
| `cnpj` | Liga a empresa às fontes oficiais e gera o selo de verificação. Aceita o formato alfanumérico de 2026. Não é publicado no site |
| `site`, `linkedin`, `pagina_de_vagas` | Links oficiais da empresa |
| `nome`, `area_principal`, `area_secundaria`, `tipo`, `descricao` | Só para empresas `md-`. As do diretório mantêm os dados da fonte |
| `ocultar` | Tira a empresa do site. Aceita `pessoa_fisica` (CNPJ de MEI ou empresário individual) e `cnpj_baixado`. Não guarde o CNPJ nesses casos |

## Regras

- Todos os links começam com `https://`.
- O LinkedIn precisa ser a página da empresa (`/company/`). Perfil pessoal (`/in/`) é recusado.
- Nenhum dado de pessoa: sem nomes de sócios, e-mails ou telefones.
- Um `id` e um CNPJ aparecem uma vez só.
- Empresas `md-` precisam de `nome` e `area_principal`.
- Nenhum CPF ou dado de pessoa física entra no site: empresa com CNPJ de pessoa física é ocultada, mesmo que divulgue o próprio cadastro.
- Um CNPJ da curadoria que volte da Receita como pessoa física ou baixado tira a empresa do site automaticamente na coleta.

## Sugestões automáticas

A ferramenta `manguestack-sugerir` lê o site oficial das empresas que ainda não estão na curadoria e sugere o próximo lote. Ela nunca altera `empresas.yaml`: só escreve dois arquivos para revisão em `curadoria/sugestoes/`, pasta que o git ignora.

Na pasta `etl`, depois de uma coleta:

```
.venv\Scripts\manguestack-sugerir.exe --lote 30
```

- `sugestoes.md` lista cada empresa com o que foi encontrado e o que precisa ser conferido
- `sugestoes.yaml` traz as entradas no formato da curadoria, prontas para copiar depois da revisão

O que a ferramenta faz sozinha:

- busca no site oficial o LinkedIn da empresa, a página de vagas e o CNPJ no formato oficial
- confere o CNPJ na BrasilAPI e descarta MEI, empresário individual e cadastro que não esteja ativo
- compara a razão social com o nome da empresa e aponta quando não batem
- testa se a página de vagas responde
- marca para revisão quando o site cita mais de um LinkedIn

O que fica com quem revisa: confirmar que o CNPJ é da empresa, que o LinkedIn é a página oficial e que a página de vagas é da própria empresa. Cada lote, de 20 a 50 empresas, entra por PR.

## Curadoria semanal

Toda segunda, o workflow de publicação roda `manguestack-sugerir --aplicar --lote 50` sobre as empresas publicadas no site:

1. Sugestões **prontas** (CNPJ ativo, razão social igual ao nome da empresa e nada a conferir) são acrescentadas no fim de `empresas.yaml` e vão direto para a `main`, num commit do `github-actions[bot]`. A coleta da mesma execução já as publica.
2. As demais vão para o PR **Curadoria: sugestões da semana para revisão**, no ramo `curadoria/revisao`, com o relatório no corpo. Confira cada linha, corrija ou apague o que estiver errado e faça o merge.
3. Enquanto esse PR estiver aberto, as novas sugestões para revisão esperam. As prontas continuam entrando toda semana.

Cada entrada só é incluída se `empresas.yaml` continuar passando em todas as regras acima. Uma pronta que quebre alguma regra (CNPJ repetido, link sem `https://`) cai na revisão com o motivo.

**Para recusar uma sugestão** (no PR ou uma que entrou automaticamente e estava errada), apague a entrada de `empresas.yaml` e ponha o id em [`ignorar.yaml`](ignorar.yaml). Sem isso, ela volta a ser sugerida na semana seguinte.

Para rodar o mesmo processo localmente, sem commit nem PR:

```
.venv\Scripts\manguestack-sugerir.exe --aplicar --lote 50
```
