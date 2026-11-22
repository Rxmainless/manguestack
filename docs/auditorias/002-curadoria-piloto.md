# Auditoria 002 — Curadoria piloto

> Data: 2026-11-22 · Escopo: 20 empresas do diretório do Porto Digital

## Objetivo

Testar com empresas reais se a curadoria cumpre o papel que a proposta 001 dá a ela: levar quem procura até quem faz, com o LinkedIn da empresa, a página de vagas e um selo de verificação cadastral, sem publicar dado de pessoa.

## Método

1. Leitura do site oficial de cada empresa que o diretório informa (420 de 438), buscando só o que a própria empresa publica: link do LinkedIn, página de vagas e CNPJ.
2. Aceito apenas CNPJ no formato oficial e com dígito verificador válido.
3. Conferência de cada CNPJ na BrasilAPI: situação ativa, razão social compatível com a empresa e natureza jurídica de sociedade, nunca empresário individual ou MEI.
4. Escolha de 20 empresas com ramos e portes diferentes; teste de resposta de cada página de vagas.
5. Coleta completa pelo pipeline e conferência no site.

## Números

| Varredura dos sites oficiais | Total |
|---|---|
| Empresas com site no diretório | 420 |
| Sites que responderam | 364 |
| Sites fora do ar ou com erro | 56 |
| Publicam LinkedIn da empresa | 172 |
| Publicam página de vagas | 91 |
| Publicam CNPJ | 108 |
| Publicam os três | 21 |

| Piloto | Total |
|---|---|
| Empresas curadas | 20 |
| Com página de vagas | 13 |
| Com LinkedIn da empresa | 18 |
| Verificadas pelo CNPJ, todas ativas | 20 |
| Também no cadastro municipal de TI | 11 |

Ramos cobertos: saúde, energia, educação, finanças, jurídico, logística, varejo, comunicação, indústria e software.

## Critérios

| Critério | Resultado |
|---|---|
| Nenhum dado pessoal publicado | Aprovado. O arquivo publicado não tem CNPJ, razão social nem sócios |
| Todo link da curadoria responde | Aprovado. 13 de 13 páginas de vagas responderam |
| "Ver vagas" leva à vaga da empresa em até 2 cliques a partir da lista | Aprovado. Filtro "Com página de vagas" → empresa → Ver vagas |
| Selo só para empresa ativa | Aprovado. 20 de 20 ativas |
| Curadoria validada na CI | Aprovado. O teste lê o arquivo real e aplica todas as regras |

## Achados

- **CNPJ de pessoa física.** Três empresas publicam CNPJ de MEI ou empresário individual, com nome de pessoa na razão social. Ficaram fora, e a regra deve continuar valendo na escala.
- **CNPJ que não é da empresa.** Um site mostra o CNPJ de outra empresa. A razão social precisa ser conferida, não só o dígito verificador.
- **CNPJ baixado.** Uma empresa ainda listada no diretório tem o CNPJ baixado na Receita.
- **Falsos positivos.** A busca por CNPJ no código das páginas encontra números decimais parecidos; só o formato oficial é confiável.
- **Sites fora do ar.** 56 sites do diretório não respondem, o que indica dados desatualizados na fonte.
- **Empresas repetidas no diretório.** FBR Digital aparece com dois ids e o mesmo CNPJ.
- **Logos claros.** Alguns logos brancos ficam invisíveis no fundo branco do quadro do logo.

## Tempo

A varredura automática leva poucos minutos para as 420 empresas. O que exige cuidado humano é a conferência da razão social e a escolha da página de vagas certa: cerca de 1 a 2 minutos por empresa.

## Próximos passos

1. Transformar a varredura em uma ferramenta do repositório que sugere entradas de curadoria para revisão humana, sem gravar nada sozinha.
2. Escalar em lotes de 20 a 50 empresas por PR.
3. Avisar no relatório da coleta quando um site do diretório não responder.
4. Fundo neutro no quadro do logo para não esconder logos claros.
