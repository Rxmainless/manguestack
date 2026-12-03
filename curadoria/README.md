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
| `citar` | `false` para a empresa não aparecer pelo nome nas novidades nem no post semanal do LinkedIn. Ela continua no diretório |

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

### Autocorreção

Antes de procurar campos novos, `manguestack-rechecar` testa de novo os links já publicados. Só **erros definitivos** contam como falha:

| Resposta | Conta como |
|---|---|
| Página não existe (404, 410), domínio sumiu, desvio para outro site sem o nome da empresa | Falha |
| Recusa (401, 403), limite de acessos (429), anti-robô, demora, erro do servidor (5xx) | Não deu para saber: nada muda |
| Página responde no próprio site | Ok, e a memória do link zera |

- Um link **do bot** com falha em **2 semanas seguidas** sai de `automatica.yaml` e, com isso, do site.
- O **LinkedIn** nunca sai por teste de resposta, porque o LinkedIn bloqueia robôs: ele só sai quando o site oficial da empresa deixa de citá-lo por 2 semanas.
- Um link escrito por pessoas em `empresas.yaml` **nunca é apagado**: depois de 2 semanas com erro, vira aviso na issue "Exceções da semana".
- Um link que fica 8 semanas sem resposta clara também vira aviso.
- Se mais de 30% dos links falharem na mesma semana, o problema provavelmente é a rede do GitHub Actions: nada é removido, a memória não muda e a issue avisa.

A memória entre semanas fica em `saude.yaml`, escrito só pelo bot.

Para rodar localmente (grava só `automatica.yaml`), na pasta `etl`, depois de uma coleta:

```
.venv\Scripts\manguestack-curar.exe
```

A ferramenta `manguestack-sugerir`, descrita acima, continua disponível para montar lotes revisados à mão.

## Empresas registradas

Além das empresas do Porto Digital, o diretório mostra empresas de tecnologia com registro oficial no Recife ([Proposta 003](../docs/propostas/003-empresas-registradas.md)). Toda segunda, `manguestack-registrar` confere até **500 CNPJs** do cadastro de TI da Prefeitura na BrasilAPI, uma consulta por segundo: primeiro os nunca consultados, depois as registradas com conferência de mais de 12 semanas.

Uma empresa entra quando é pessoa jurídica ativa no Recife, com atividade principal de TI na Receita (CNAE 62 ou 63), sem MEI nem empresário individual, com um nome que não tem nome nem sobrenome comum de pessoa, com **2 ou mais sócios ou porte acima de microempresa**, e quando ainda não está no diretório do Porto Digital (mesmo CNPJ ou uma palavra forte do nome em comum).

| Arquivo | Quem escreve | Para quê |
|---|---|---|
| `registradas.yaml` | Só o bot | As empresas aprovadas, com id `rg-0001`, nome, atividade, bairro, ano e data da conferência. Quem sai fica com a data de saída, e o id nunca é reaproveitado |
| `recusadas.txt` | Só o bot | Os CNPJs recusados, **só como código irreversível** (HMAC com o segredo `REGISTRO_SEGREDO`) e a data. Sem o segredo, nenhum código leva a um CNPJ |

- **Tirar uma registrada do site:** ponha o id dela (`rg-0001`) em `ignorar.yaml`.
- **Dar o site oficial a uma registrada:** acrescente em `empresas.yaml` uma entrada com o id dela e o `site`. Na semana seguinte, a curadoria automática procura LinkedIn e vagas.
- **Empresa de uma pessoa só que quer aparecer:** entra pela curadoria humana, como `md-`.
- Se mais de 10% das registradas saírem numa execução, nada muda e a issue "Exceções da semana" avisa.

Os sócios são contados e descartados na hora: nenhum nome de sócio é gravado em lugar nenhum.
