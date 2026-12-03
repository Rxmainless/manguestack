# Auditoria 003 — Empresas de TI da Prefeitura que podem ser publicadas

> Data: 2026-12-03 · Escopo: amostra de 200 das 3.792 empresas de TI ativas no Recife · Alimenta: Proposta 003 (a escrever)

## Pergunta

Hoje o site mostra as 433 empresas do diretório do Porto Digital. O cadastro da Prefeitura tem cerca de 3.800 empresas de TI ativas (CNAE 62 e 63), mas a [Proposta 001](../propostas/001-fase-1-conhecer-e-conectar.md) só usa esse cadastro para números agregados, porque ele mistura empresas com MEIs, que são pessoas físicas.

**Quantas dessas empresas poderiam aparecer no site, uma a uma, sem expor dados de pessoas?**

## Método

1. Leitura do arquivo completo de empresas ativas da Prefeitura, só com as colunas seguras (CNPJ, CNAE, bairro e datas): 3.792 empresas de TI, únicas por CNPJ.
2. Sorteio de 200 com semente fixa (2026), para a amostra poder ser repetida.
3. Consulta de cada CNPJ na BrasilAPI, uma por segundo.
4. Classificação em memória. **Nenhum CNPJ, razão social, nome ou sócio foi gravado**: o script só imprime contagens.

Critério de **publicável** usado na amostra:
- pessoa jurídica: não é MEI nem empresário individual;
- situação ativa na Receita;
- tem um nome para exibir sem nome de pessoa: o nome fantasia, ou a razão social quando não há nome fantasia. A detecção de nome de pessoa usa a mesma lista de primeiros nomes do pipeline.

## Números

| Amostra | Empresas | % das consultadas |
|---|---|---|
| Sorteadas | 200 | — |
| Consultadas com sucesso na BrasilAPI | 196 | 100% |
| Empresário individual | 36 | 18% |
| MEI | 2 | 1% |
| Não ativas na Receita (embora ativas na Prefeitura) | 12 | 6% |
| **Pessoa jurídica ativa** | **149** | **76%** |
| ... com nome fantasia | 101 | 52% |
| ... razão social com nome de pessoa | 15 | 8% |
| ... sem nome publicável | 8 | 4% |
| **Publicável** | **141** | **72%** |
| ... no bairro do Recife (polo do Porto Digital) | 42 | 21% |

| Natureza jurídica | Empresas |
|---|---|
| Sociedade Empresária Limitada | 153 |
| Empresário (Individual) | 38 |
| Sociedade Anônima Fechada | 2 |
| Empresa Simples de Inovação | 2 |
| Consórcio de Sociedades | 1 |

| Porte | Empresas |
|---|---|
| Microempresa | 153 |
| Empresa de pequeno porte | 24 |
| Demais | 19 |

**O que as publicáveis fazem** (atividade principal na Receita): suporte e manutenção em TI (31), desenvolvimento de software sob encomenda (31), consultoria em TI (29), software customizável (14), software não customizável (14), dados e hospedagem (7), outros serviços de informação (6), portais e conteúdo (5).

**Quando abriram:** 98 das 141 publicáveis abriram nos anos 2020; 27 nos anos 2010; 16 antes disso.

## Projeção para as 3.792

| Recorte | Projeção | Faixa provável (95%) |
|---|---|---|
| Publicáveis | **~2.700** | 2.480 a 2.970 |
| Publicáveis no polo | ~810 | 590 a 1.030 |
| Somadas às 433 do Porto Digital (sem descontar repetidas) | ~3.100 | — |

Mesmo na ponta baixa, só esta camada teria cerca de 2.480 empresas, 65% das empresas de TI ativas do Recife, contra as 433 de hoje.

## Achados

- **A maior parte é publicável.** 72% das empresas da amostra são pessoas jurídicas ativas com um nome que não é de pessoa.
- **O cadastro da Prefeitura está atrasado.** 6% das empresas "ativas" na Prefeitura já não estão ativas na Receita. Cada empresa precisa ser conferida na BrasilAPI antes de aparecer, e de novo periodicamente.
- **Empresário individual é comum.** 19% são MEI ou empresário individual, ou seja, pessoas físicas. A regra atual de ocultar esses casos precisa valer também aqui.
- **Muitas são empresas de uma pessoa só.** 78% são microempresas e 70% das publicáveis abriram nos anos 2020. Isso combina com profissionais que abrem uma LTDA para trabalhar como PJ. Essas empresas não são pessoas físicas, mas muitas vezes representam uma única pessoa, e não contratam. A segunda amostra mediu isso (veja abaixo).
- **A detecção de nome de pessoa é parcial.** Ela reconhece primeiros nomes, mas não sobrenomes soltos ("SILVA CONSULTORIA LTDA"). Antes de publicar, ela precisa cobrir sobrenomes comuns.
- **As páginas seriam mais simples.** Sem o diretório do Porto Digital, não há descrição, logo nem tecnologias. A página teria nome, atividade na Receita, bairro e ano de abertura. Quando a curadoria automática achar o site, ganharia LinkedIn e vagas.
- **Tempo de coleta.** A BrasilAPI aceita uma consulta por segundo: as 3.792 levam cerca de 1 hora. Em lotes de 500 por semana, a primeira passada termina em 8 semanas.
- **Repetidas.** Parte das 433 do Porto Digital também está no cadastro da Prefeitura. Só dá para cruzar pelo CNPJ, que hoje só as empresas com curadoria têm.

## Segunda amostra: empresas de uma pessoa só

Mesmas 200 empresas (semente 2026), olhando só as 141 publicáveis. Também aqui nada foi gravado além de contagens.

| Sócios | Empresas | % das publicáveis |
|---|---|---|
| 1 | 87 | 62% |
| 2 | 36 | 26% |
| 3 | 11 | 8% |
| 4 ou mais | 7 | 5% |

| Capital social | Empresas |
|---|---|
| Até R$ 10 mil | 47 |
| R$ 10 mil a 50 mil | 52 |
| R$ 50 mil a 100 mil | 14 |
| R$ 100 mil ou mais | 28 |

| Sinal | Empresas | % das publicáveis |
|---|---|---|
| 2 ou mais sócios | 54 | 38% |
| Porte acima de microempresa | 38 | 27% |
| Capital de R$ 100 mil ou mais | 28 | 20% |
| Sócio que é outra empresa | 6 | 4% |
| **2+ sócios ou porte acima de micro** | **70** | **50%** |
| 1 sócio e microempresa (provável PJ de uma pessoa) | 71 | 50% |
| Nome com sobrenome comum ("Silva", "Cavalcanti"…) | 5 | 4% |

- **Metade das publicáveis é, muito provavelmente, uma pessoa trabalhando como PJ**: um sócio só, microempresa. Elas não são pessoas físicas, mas listá-las uma a uma mostraria, na prática, profissionais e não empresas, e a sede delas costuma ser o endereço de casa, o que torna até o bairro um dado sensível.
- **A outra metade tem sinais de empresa de verdade**: dois ou mais sócios, ou porte acima de microempresa.
- **A BrasilAPI não devolve e-mail nem site.** O sinal "tem site próprio" não pôde ser medido por aqui; nenhuma das 141 trouxe e-mail. Ele fica para a curadoria automática, depois de a empresa estar listada.
- **Sobrenomes:** 5 nomes exibidos tinham sobrenome comum; o filtro de nomes precisa cobri-los.

### Projeção com o filtro "2+ sócios ou porte acima de micro"

| Recorte | Projeção | Faixa provável (95%) |
|---|---|---|
| Empresas registradas publicáveis com o filtro | **~1.350** | 1.100 a 1.610 |
| Somadas às 433 do Porto Digital (sem descontar repetidas) | ~1.780 | — |
| Parcela das ~3.800 empresas de TI do Recife | ~47% | — |

As empresas de uma pessoa só continuam contando nos números do panorama e podem entrar no diretório se pedirem, pelo canal de pedidos.

## Próximos passos

1. **Escrever a Proposta 003** com a camada "empresas registradas": pessoas jurídicas ativas, sem nome de pessoa (primeiros nomes e sobrenomes), com 2+ sócios ou porte acima de microempresa, separadas das embarcadas do Porto Digital e com a fonte visível no site.
2. **Fonte da lista completa: BrasilAPI no ritmo atual.** Decidido em 2026-12-03: seguir com uma consulta por segundo, em lotes semanais, sem acelerar e sem baixar os arquivos em massa da Receita, para não sobrecarregar o serviço gratuito. Em lotes de 500 por semana, a primeira passada pelas ~3.800 leva cerca de 8 semanas.
3. **Ampliar a detecção de nomes de pessoa** para sobrenomes comuns e testar com a mesma amostra.
4. **Inclusão a pedido** para empresas de uma pessoa só que queiram aparecer.
