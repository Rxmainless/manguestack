# MangueStack · Proposta 003 — Empresas registradas: além do Porto Digital

> Status: **em revisão** · Ciclo: inovar → planejar → melhorar → consolidar
> Depende de: [Proposta 002](002-pipeline-autonomo-e-novidades.md) · Baseada em: [Auditoria 003 — empresas de TI da Prefeitura](../auditorias/003-empresas-da-prefeitura.md)

## 1. Objetivo

Hoje o site mostra as 433 empresas do diretório do Porto Digital. O cadastro da Prefeitura tem cerca de **3.800 empresas de TI ativas** no Recife. Um programador que procura onde trabalhar, ou uma pesquisadora que estuda o setor, só encontra uma em cada nove.

Esta proposta cria uma segunda camada no diretório, as **empresas registradas**: empresas de TI do Recife que não estão no diretório do Porto Digital, mas que aparecem no cadastro oficial e passam por filtros de privacidade. A Auditoria 003 projeta **cerca de 1.350 empresas novas** (faixa provável de 1.100 a 1.610). Com isso, o site passa de 433 para cerca de **1.780 empresas**, perto de metade do setor.

| Entrega | Resultado |
|---|---|
| **Seleção segura** | Só pessoas jurídicas ativas, sem nome de pessoa, com sinais de empresa de verdade |
| **Coleta gradual** | 500 CNPJs por semana na BrasilAPI, no ritmo atual de uma consulta por segundo |
| **Nova camada no site** | Empresas registradas no diretório, com a origem clara e páginas próprias |
| **Saída a pedido** | Qualquer empresa pode pedir para sair; empresas de uma pessoa só podem pedir para entrar |

## 2. O que a Auditoria 003 mostrou

| Na amostra de 200 empresas "ativas" da Prefeitura | % |
|---|---|
| Empresário individual ou MEI (pessoa física) | 19% |
| Já não estão ativas na Receita | 6% |
| Pessoa jurídica ativa com nome publicável | 72% |
| ... das quais têm 1 sócio só e são microempresas (provável PJ de uma pessoa) | 50% |
| ... das quais têm 2+ sócios ou porte acima de microempresa | 50% |

Três conclusões guiam esta proposta:

1. **O cadastro da Prefeitura não basta sozinho.** Ele está atrasado (6% já fecharam) e mistura pessoas físicas. Toda empresa precisa ser conferida na Receita antes de aparecer.
2. **Metade das empresas publicáveis é, na prática, uma pessoa.** Listá-las mostraria profissionais, e não empresas, e o bairro da sede delas costuma ser o bairro de casa.
3. **A outra metade é o público certo**: empresas com sócios ou porte para contratar, fazendo suporte, software sob encomenda, consultoria, produto próprio e dados.

## 3. Mudança em relação à Proposta 001

A Proposta 001 decidiu que "empresas individuais só aparecem a partir do diretório, da curadoria ou de pedidos das empresas", e que o cadastro da Prefeitura alimentaria só os números. Esta proposta abre uma exceção controlada: **o cadastro da Prefeitura passa a indicar candidatas**, e cada uma só aparece depois de conferida na Receita e aprovada pelos filtros da seção 4. Os números do panorama continuam iguais.

## 4. Quem entra

Uma empresa do cadastro de TI da Prefeitura (CNAE 62 e 63) vira **empresa registrada** quando cumpre **todas** as regras:

| Regra | Por quê |
|---|---|
| Não é MEI nem empresário individual | São pessoas físicas (princípio 1) |
| Situação **ativa** na Receita | O cadastro da Prefeitura está atrasado |
| Sede no Recife segundo a Receita | Mesma razão |
| Tem um nome para exibir sem nome de pessoa: o nome fantasia ou, na falta dele, a razão social | Nada de nome de pessoa no site |
| **2 ou mais sócios, ou porte acima de microempresa** | Separa empresas de profissionais que trabalham como PJ |
| Não está no diretório do Porto Digital | Evita a mesma empresa duas vezes |

### 4.1 Filtro de nomes de pessoa

O filtro atual reconhece primeiros nomes ("JOÃO", "MARIA"). A auditoria encontrou nomes que passariam só com sobrenome ("SILVA CONSULTORIA"). O filtro passa a cobrir também os sobrenomes mais comuns do Brasil e de Pernambuco. Na dúvida, a empresa não entra.

### 4.2 Dados que são lidos e descartados

Da resposta da BrasilAPI, o pipeline só guarda: nome exibido, natureza jurídica (só para a regra), porte, situação, município, atividade principal e data de abertura. **A lista de sócios é lida só para contar quantos são e descartada na hora**: nenhum nome, CPF parcial ou qualificação de sócio vai para disco, git ou site. O CNPJ não aparece no site, como já acontece com as embarcadas.

A atividade principal entra no `empresas.json` como um campo novo, `atividade`, que precisa ser incluído na lista de campos permitidos da checagem de privacidade. Qualquer outro campo continua bloqueando a publicação.

### 4.3 Repetidas com o Porto Digital

- Pelo CNPJ: quando a embarcada tem CNPJ na curadoria (humana ou automática), a registrada com o mesmo CNPJ é descartada.
- Pelo nome: os nomes raramente são iguais ("PITANG" no cadastro, "PITANG Consultoria e sistemas S.A." no diretório). Por isso a comparação usa as **palavras fortes** do nome, a mesma regra da curadoria automática: sem acentos, sem termos genéricos ("tecnologia", "sistemas", "ltda"…). Quando uma palavra forte da registrada aparece no nome de uma embarcada, a registrada é descartada.
- Essa regra erra para o lado seguro: duas empresas diferentes com uma palavra forte em comum ("Alfa Saúde" e "Alfa Educação") fazem a registrada ficar de fora. A quantidade de descartes por nome aparece no resumo da execução, para medir se a regra está cortando demais.

## 5. Como vai funcionar

```
GitHub Actions (toda segunda, junto com a coleta)
  1. Prefeitura   → lista de CNPJs de TI ativos (já é coletada hoje)
  2. escolher     → até 500 CNPJs da semana: primeiro os nunca consultados,
                    depois as registradas com conferência mais antiga
  3. BrasilAPI    → uma consulta por segundo (~8 minutos)
  4. filtrar      → regras da seção 4; sócios contados e descartados
  5. registrar    → commit do bot em curadoria/registradas.yaml (só as aprovadas)
  6. publicar     → as registradas entram em empresas.json com origem "registro"
```

### 5.1 Ritmo

Seguindo a decisão da Auditoria 003, a BrasilAPI continua com **uma consulta por segundo** e **lotes de 500 por semana**, sem acelerar e sem os arquivos em massa da Receita.

| Período | O que acontece |
|---|---|
| Semanas 1 a 8 | Primeira passada pelas ~3.800; cerca de 170 empresas novas por semana |
| Depois | Empresas novas da Prefeitura entram na semana seguinte; cada registrada é reconferida a cada 12 semanas, e quem fechou ou virou MEI sai |

### 5.2 Onde fica cada informação

| Informação | Onde | Por quê |
|---|---|---|
| Empresas aprovadas (CNPJ, id, nome exibido, data da conferência) | `curadoria/registradas.yaml`, escrito só pelo bot | Mesmo padrão de `automatica.yaml`: auditável e reversível com `git revert`. Só empresas, nunca pessoas |
| CNPJs recusados e a data da consulta | `curadoria/recusadas.txt`, escrito só pelo bot, **só como código irreversível** (HMAC com um segredo do repositório) e a data | Evita consultar de novo toda semana, sem guardar em lugar nenhum a lista legível de MEIs e empresários individuais |
| Sócios, razão social de recusadas, qualquer dado de pessoa | Lugar nenhum | Lidos em memória e descartados |

**Por que não o cache do GitHub Actions:** o GitHub apaga caches que ficam 7 dias sem uso, e a execução é semanal. O cache poderia sumir toda semana, e o lote de 500 seria gasto reconsultando recusadas em vez de achar empresas novas. Um arquivo no git com códigos irreversíveis é durável e não expõe ninguém: sem o segredo, os códigos não levam a CNPJ nenhum. Isso não fere o princípio "nenhum dado no git", porque o arquivo não contém dado legível de empresa nem de pessoa.

Se o segredo vazar, ele é trocado e o arquivo é apagado; o único efeito é consultar de novo as recusadas ao longo de algumas semanas.

Cada registrada recebe um **id próprio e estável** (`rg-0001`, `rg-0002`…), atribuído pelo bot. O CNPJ nunca vira endereço de página. Um id nunca é reaproveitado: se a empresa sair e voltar, recebe o mesmo id, guardado em `registradas.yaml` com a data de saída.

## 6. No site

### 6.1 Diretório

- As registradas aparecem **junto com as embarcadas**, na mesma busca e nos mesmos filtros de área e de vagas.
- **Área:** o diretório do Porto Digital classifica por setor (Educação, Saúde, Finanças…), e o cadastro só diz a atividade de TI. A área das registradas vem da atividade: CNAE 62 vira "Consultoria e Desenvolvimento de Sistemas", que já é a área mais comum entre as embarcadas, e CNAE 63 vira uma área nova, "Dados e Internet". Sem isso o site descartaria as registradas, porque toda empresa precisa de uma área.
- **Dados parciais:** os avisos de dados faltando hoje falam do Porto Digital ("O diretório do Porto Digital não informa o site desta empresa"). As registradas ganham textos próprios ("O cadastro oficial não informa o site; a empresa pode enviar o dela"), e a falta de tecnologias não conta como pendência para elas.
- Novo filtro **"Origem"**: Porto Digital, empresas registradas ou todas (padrão).
- Cada card de registrada leva a etiqueta **"Registro oficial"**, para quem visita saber de onde ela veio.
- A contagem do topo passa a dizer, por exemplo, "1.780 empresas · 433 do Porto Digital".

### 6.2 Página da empresa registrada

| Mostra | Fonte |
|---|---|
| Nome | Receita Federal (nome fantasia ou razão social) |
| O que faz: a atividade principal, por exemplo "Desenvolvimento de programas de computador sob encomenda" | Receita Federal |
| Bairro e ano de abertura | Prefeitura do Recife (ODbL) |
| Selo de verificada | BrasilAPI, com a data da conferência |
| Site, LinkedIn e vagas | Curadoria (humana ou automática), quando houver |

A página não tem descrição, logo nem tecnologias, porque essas informações vêm do diretório do Porto Digital. Ela mostra um convite claro: **"Esta é a sua empresa? Envie o site oficial e apareça com LinkedIn e vagas"**, ligado ao canal de pedidos. Quando o site chega por pedido, a curadoria automática da Proposta 002 passa a procurar LinkedIn e vagas sozinha.

### 6.3 Fontes e créditos

**Licença:** bairro e ano de abertura vêm da Prefeitura, sob a licença ODbL. Como as registradas passam a ser publicadas uma a uma, o `empresas.json` vira uma base derivada dessa fonte e é publicado também sob a ODbL, com a atribuição visível, como o site já faz com os números agregados.

A página "Como usamos os dados" e o rodapé passam a explicar a nova camada: a Prefeitura indica as candidatas, a Receita confirma, e as regras de seleção ficam publicadas. As registradas entram na aba "O que há de novo" como boa notícia ("Chegaram ao diretório: 172 empresas registradas"), sem citar nomes no post semanal enquanto a empresa não tiver site ou LinkedIn confirmado.

## 7. Saída, entrada e correções

| Pedido | O que acontece |
|---|---|
| Empresa registrada pede para sair | Entra em `ignorar.yaml` e não é mais consultada. Manual, como as outras remoções (prazo de 2 dias úteis) |
| Empresa de uma pessoa só pede para entrar | Entra pela curadoria humana em `empresas.yaml`, como `md-` |
| Empresa envia o site oficial | Entra na curadoria humana; o bot completa LinkedIn e vagas |

## 8. Salvaguardas

- **Privacidade:** a checagem automática que já bloqueia CPF, e-mail, telefone e perfil pessoal vale para as registradas. Ela ganha uma regra nova: nenhum nome exibido pode conter nome ou sobrenome da lista de pessoas.
- **Disjuntor próprio:** o limite de 15% de mudanças da Proposta 002 não se aplica às entradas novas de registradas, que já são limitadas pelo lote de 500. Vale outro limite: se mais de 10% das registradas saírem numa execução, nada é publicado e a issue "Exceções da semana" é aberta. A issue vem da etapa 2 da Proposta 002; até ela existir, o disjuntor só falha a execução, e o GitHub avisa por e-mail.
- **Queda da fonte:** se a Prefeitura ou a BrasilAPI falharem, as registradas já publicadas continuam no site e a semana fica sem lote.
- **Custo zero:** cerca de 8 minutos a mais por semana no GitHub Actions.

## 9. Ordem de execução

Cada etapa vira uma branch e um PR, depois da etapa 1 da Proposta 002 (PR #18):

1. **Seleção.** Filtro de nomes com sobrenomes, regras da seção 4 e testes com casos fictícios. Sem rede e sem mudança no site.
2. **Coleta em lotes.** Escolha dos 500 da semana, `recusadas.txt` com HMAC, `registradas.yaml`, ids `rg-` e o disjuntor próprio.
3. **Site.** Registradas no `empresas.json` com origem "registro", campo `atividade`, área a partir do CNAE, filtro de origem, etiqueta, página da empresa registrada, textos de pendências e de fontes, e licença ODbL.
4. **Integração.** Entrada nas novidades (quando a etapa 3 da Proposta 002 existir) e convite para enviar o site.

## 10. Critérios de aceitação

- [ ] Nenhuma empresa MEI, de empresário individual, inativa ou fora do Recife aparece como registrada (teste com casos fictícios).
- [ ] Nenhum nome exibido contém primeiro nome ou sobrenome da lista de pessoas.
- [ ] Empresas com 1 sócio e porte de microempresa não aparecem.
- [ ] Nomes, CPFs e qualificações de sócios nunca são gravados em disco, git, cache ou site.
- [ ] `recusadas.txt` guarda só códigos irreversíveis e a data da consulta; sem o segredo, nenhum código leva a um CNPJ (teste).
- [ ] Toda registrada tem área e aparece no site; os avisos de dados parciais falam do cadastro oficial, não do Porto Digital.
- [ ] Uma registrada com o mesmo CNPJ ou nome de uma embarcada não aparece duas vezes.
- [ ] Cada execução faz no máximo 500 consultas, a uma por segundo.
- [ ] O diretório mostra a origem de cada empresa e filtra por ela; funciona no celular.
- [ ] A página da empresa registrada mostra a fonte e a data de cada dado.
- [ ] Uma empresa em `ignorar.yaml` some do site na execução seguinte.
- [ ] Custo continua zero.

## 11. Fora do escopo

- **Empresas de uma pessoa só** listadas automaticamente: só entram a pedido.
- **Arquivos em massa da Receita** e **ritmo maior na BrasilAPI**: decisão da Auditoria 003.
- **Descobrir o site das registradas sozinho** (por busca na web, por exemplo): pode vir numa proposta própria. Por enquanto o site chega por pedido.
- **Empresas de outros CNAEs** (como comércio de informática ou telecomunicações): a camada segue a mesma definição de TI do panorama, CNAE 62 e 63.
- **Empresas de fora do Recife** (região metropolitana): proposta própria.

## 12. Decisões que preciso de você

1. **Filtro de empresa de verdade.** "2 ou mais sócios, ou porte acima de microempresa", como medido na auditoria. (Recomendado.)
2. **Bairro na página.** Mostrar o bairro das registradas, que pelo filtro já não são empresas de uma pessoa só. (Recomendado: mostrar.)
3. **Diretório misturado.** Registradas e embarcadas na mesma lista, com etiqueta e filtro de origem, em vez de uma página separada. (Recomendado.)
4. **Recusadas como código irreversível no git.** Guardar as recusadas em `curadoria/recusadas.txt`, só como HMAC, porque o cache do GitHub Actions some após 7 dias sem uso. Exige criar um segredo no repositório (`REGISTRO_SEGREDO`), que você cadastra. (Recomendado.)
6. **Área "Dados e Internet".** Criar essa área nova para as empresas de CNAE 63, em vez de colocá-las em "Consultoria e Desenvolvimento de Sistemas". (Recomendado.)
5. **Post semanal.** Não citar registradas pelo nome no post do LinkedIn enquanto não tiverem site ou LinkedIn confirmado, porque a empresa pode nem saber que está no hub. (Recomendado.)
