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

## Curadoria automática

Toda segunda, o workflow de publicação roda `manguestack-curar` (Proposta 002). Para cada empresa do diretório com algum campo faltando, ele lê o site oficial e decide **cada campo sozinho**:

| Campo | Aprovado quando | Na dúvida |
|---|---|---|
| LinkedIn | O endereço `/company/` cita uma palavra marcante do nome da empresa e é o único assim | Omite |
| Página de vagas | Responde e fica no domínio da empresa, ou numa plataforma conhecida (Gupy, Solides…) com o nome da empresa | Omite |
| CNPJ | Ativo, não é MEI nem empresário individual, razão social ou nome fantasia confere, e não pertence a outra empresa | Omite |

Antes de procurar, ele descarta os links de crédito de terceiros ("desenvolvido por Agência X") e respeita o `robots.txt` de cada site. Campos omitidos são procurados de novo na semana seguinte.

### Três arquivos

| Arquivo | Quem escreve | Para quê |
|---|---|---|
| `empresas.yaml` | Pessoas, por PR | Correções, empresas `md-`, ocultações. **Sempre vence** o que o bot encontrou |
| `automatica.yaml` | Só o bot | O que as regras aprovaram, com a data da verificação. Não edite à mão |
| `ignorar.yaml` | Pessoas, por PR | O que o bot não deve preencher |

- **O bot errou um campo?** Escreva o valor certo em `empresas.yaml`, que vence. Na execução seguinte o bot tira o campo dele do arquivo.
- **O bot não deve preencher algo?** Ponha em `ignorar.yaml` o id (empresa toda) ou `{id, campos: [linkedin]}` (só alguns campos).
- **Desfazer uma semana inteira:** `git revert` do commit `chore(curadoria): curadoria automática da semana`.

Na página da empresa, os links do bot aparecem como "Site oficial da empresa (verificação automática)" e os da curadoria como "Curadoria MangueStack".

Para rodar localmente (grava só `automatica.yaml`), na pasta `etl`, depois de uma coleta:

```
.venv\Scripts\manguestack-curar.exe
```

A ferramenta `manguestack-sugerir`, descrita acima, continua disponível para montar lotes revisados à mão.
