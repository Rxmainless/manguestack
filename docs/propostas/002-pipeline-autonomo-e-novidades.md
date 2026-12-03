# MangueStack · Proposta 002 — Pipeline autônomo, "O que há de novo" e crédito às empresas

> Status: **em revisão** · Ciclo: inovar → planejar → melhorar → consolidar
> Depende de: [Proposta 001](001-fase-1-conhecer-e-conectar.md) · Baseada em: [Auditoria 002 — curadoria piloto](../auditorias/002-curadoria-piloto.md)
> Evolui: PR #18 (curadoria semanal híbrida)

## 1. Objetivo

A MangueStack precisa se manter atualizada **sem depender de uma pessoa**. Quem mantém o projeto tem curso, faculdade e estágio, e não pode revisar curadoria toda semana. Esta proposta leva o pipeline do modelo "a máquina sugere, a pessoa aprova" para o modelo **"a máquina coleta, verifica, aprova e se corrige; a pessoa só cuida de exceções"**.

Um hub só cumpre o seu papel se as pessoas o encontram. Por isso a proposta também transforma cada atualização em **crédito às empresas publicadas** e em conteúdo pronto para circular no LinkedIn. As empresas ganham visibilidade, e a MangueStack cresce junto quando elas compartilham.

| Entrega | Resultado |
|---|---|
| **Aprovação autônoma** | Cada campo da curadoria é aprovado ou descartado por regras, sem PR de revisão |
| **Autocorreção** | Links já publicados são testados toda semana e saem do site quando morrem de fato |
| **Disjuntores** | Mudanças fora do normal travam a publicação e abrem uma issue |
| **"O que há de novo"** | Nova aba com as novidades do site e dos dados, gerada sem trabalho manual |
| **Crédito e visibilidade** | Páginas que aparecem bem no LinkedIn, post semanal pronto, crédito às empresas e selo para elas usarem |

## 2. Por que dá para confiar na aprovação automática

A Auditoria 002 conferiu à mão 20 empresas e varreu 420 sites. Todos os problemas encontrados caem em dois grupos:

| Problema | Casos | Quem resolve |
|---|---|---|
| CNPJ de MEI ou empresário individual | 3 | Regra automática (natureza jurídica e opção pelo MEI) |
| CNPJ baixado na Receita | 1 | Regra automática (situação cadastral) |
| Número decimal confundido com CNPJ | vários | Regra automática (formato oficial e dígito verificador) |
| CNPJ de outra empresa no site | 1 | Regra automática (razão social não confere com o nome) |
| Dois LinkedIns no site, qual página de vagas usar | — | **Julgamento humano** |

Nenhum dado errado chegou ao site por falta de uma regra. O julgamento humano só entra quando há **ambiguidade**, e a ambiguidade tem uma saída segura que dispensa a pessoa: **omitir o campo e tentar de novo na semana seguinte**. O site mostra menos dados, mas nunca um dado errado.

O princípio que sustenta isso: **tudo vem do site oficial da própria empresa**. O sistema não interpreta, só transcreve o que a empresa afirma sobre si, e só quando consegue confirmar que a afirmação é sobre ela mesma (seção 4).

### 2.1 Riscos que esta proposta trata

A revisão da primeira versão desta proposta apontou três riscos que a aprovação automática cria. Cada um tem uma resposta nas seções seguintes:

| Risco | Exemplo | Resposta |
|---|---|---|
| **Crédito de agência** | O rodapé diz "desenvolvido por Agência X" com o LinkedIn da agência, o único `/company/` da página | O LinkedIn precisa ter o nome da empresa; links em blocos de crédito são ignorados (seção 4.1) |
| **Bloqueio confundido com site fora do ar** | Um site com proteção anti-robô recusa o acesso do GitHub Actions | Só erros definitivos contam como falha (seção 5) |
| **Erro silencioso** | Um dado plausível, mas errado, passa sem ninguém ver | A página separa "verificação automática" de "curadoria" e convida a empresa a corrigir (seções 4.3 e 8.1) |

## 3. Como vai funcionar

```
GitHub Actions (toda segunda e manualmente)
  1. coletar      → diretório do Porto Digital, Prefeitura, BrasilAPI (como hoje)
  2. descobrir    → varre o site oficial das empresas sem curadoria ou com campos faltando
  3. decidir      → aprova ou descarta cada campo pelas regras da seção 4
  4. rechecar     → testa todos os links já publicados (seção 5)
  5. disjuntores  → privacidade, queda brusca e limite de mudanças (seção 6)
  6. registrar    → commit do bot em curadoria/automatica.yaml + novidades da semana
  7. divulgar     → páginas de compartilhamento, imagem e texto do post da semana (seção 8)
  8. publicar     → build e deploy no Cloudflare Pages
```

### 3.1 Dois arquivos de curadoria

Hoje há um só arquivo, `curadoria/empresas.yaml`. A proposta separa o que é decisão de pessoa do que é decisão da máquina:

| Arquivo | Quem escreve | Para quê |
|---|---|---|
| `curadoria/empresas.yaml` | Pessoas, por PR | Correções, empresas `md-` fora do diretório, ocultações. **Sempre vence.** |
| `curadoria/automatica.yaml` | Só o bot | Campos aprovados pelas regras, com a data da última verificação de cada um |
| `curadoria/ignorar.yaml` | Pessoas, por PR | Ids ou campos que o bot não deve preencher de novo |

Assim a pessoa nunca disputa o mesmo arquivo com o bot, uma correção manual nunca é sobrescrita e qualquer semana pode ser desfeita com `git revert` do commit do bot.

**Mudança em relação à Proposta 001:** a 001 diz que "nada é commitado pelo pipeline". Esta proposta abre uma exceção estreita: o bot commita **apenas** `automatica.yaml`, que guarda links públicos e CNPJ de empresas, nunca dados de pessoa. Os dados coletados das fontes continuam fora do git. O commit semanal ainda mantém o repositório ativo, o que evita que o GitHub pause o agendamento após 60 dias.

## 4. Regras de aprovação, campo a campo

Hoje uma razão social que não confere trava a empresa inteira. No modelo novo, **cada campo é decidido sozinho**:

| Campo | Aprova quando | Na dúvida |
|---|---|---|
| **LinkedIn** | O endereço `/company/` contém uma palavra marcante do nome da empresa **e** é o único assim fora de blocos de crédito (seção 4.1) | Omite |
| **Página de vagas** | Responde, e fica no domínio da empresa ou numa plataforma conhecida (Gupy, Solides, InHire…) com o nome da empresa no endereço | Omite |
| **CNPJ e selo de verificada** | Formato e dígito válidos, situação ativa, não é MEI nem empresário individual, e a razão social **ou** o nome fantasia confere com o nome | Omite o CNPJ, mantém os outros campos |

"Palavra marcante" segue a regra que a ferramenta de sugestão já usa: palavras com 3 letras ou mais, sem acento, fora de uma lista de termos genéricos ("tecnologia", "sistemas", "ltda"…). Um LinkedIn numérico (`/company/1616270`) nunca é aprovado sozinho, porque não dá para conferir o nome.

Regras que não mudam:
- Nenhum CPF, nome de sócio, e-mail ou telefone é guardado; a lista de sócios da BrasilAPI é descartada na leitura.
- Um CNPJ que aparece em duas empresas não é aprovado para nenhuma.
- Todo link precisa de `https://`; perfil pessoal (`/in/`) nunca é aceito.
- O robô respeita o `robots.txt` de cada site e se identifica como `manguestack-curadoria`.
- Tudo o que a curadoria já valida na CI vale também para `automatica.yaml`.

Campos omitidos voltam a ser procurados na semana seguinte. Um campo omitido em **8 semanas seguidas** para de ser procurado por 3 meses, para não gastar consultas à toa.

### 4.1 Blocos de crédito

Agências e estúdios costumam assinar o site que fizeram, com o próprio LinkedIn, CNPJ ou página de vagas. Antes de procurar os campos, a descoberta descarta os trechos da página que são crédito de terceiros:

- elementos cujo texto contém "desenvolvido por", "criado por", "feito por", "design by", "developed by", "powered by" ou equivalentes;
- links cujo domínio é diferente do site da empresa e aparecem só no rodapé ao lado dessas expressões.

Mesmo que algum crédito escape desse filtro, a exigência do nome da empresa no endereço do LinkedIn e na razão social do CNPJ impede que o dado da agência seja aprovado. Na dúvida, o campo é omitido.

### 4.2 Empresas já curadas

Hoje a ferramenta de sugestão pula qualquer empresa que já está na curadoria. No modelo novo, a descoberta procura **os campos que faltam**: uma empresa que entrou só com LinkedIn ganha a página de vagas quando passar a publicar uma.

### 4.3 Fonte visível

A tabela "De onde vêm estes dados", na página de cada empresa, passa a separar as duas origens:

| Origem | Texto na página |
|---|---|
| `automatica.yaml` | "Publicado no site oficial da empresa · verificação automática em dd/mm/aaaa" |
| `empresas.yaml` | "Curadoria MangueStack · dd/mm/aaaa" |

Quem visita sabe o que passou por uma pessoa e o que veio da máquina, como pede o princípio "todo dado tem fonte".

## 5. Autocorreção

Toda semana, cada link publicado (site, LinkedIn, página de vagas) é testado de novo, e o CNPJ continua sendo rechecado na Receita. Só **erros definitivos** contam como falha:

| Resposta | Conta como |
|---|---|
| 404, 410, domínio que não existe mais, redirecionamento para outro domínio sem o nome da empresa | **Falha** |
| 401, 403, 429, desafio anti-robô, tempo esgotado, erro 5xx | **Não deu para saber**: o link fica e o contador não anda |
| 2xx ou 3xx para o próprio domínio | **Ok** |

| Situação | O que acontece |
|---|---|
| Link falhou 1 semana | Fica no site, marcado como pendente no registro interno |
| Link falhou 2 semanas seguidas | Sai do site automaticamente |
| Link "não deu para saber" por 8 semanas seguidas | Vira aviso na issue de exceções, sem sair do site |
| Link voltou a responder | Volta na próxima descoberta, pelas regras da seção 4 |
| CNPJ baixado ou virou MEI | Empresa ocultada na hora, como já acontece hoje |

O LinkedIn bloqueia acessos automáticos com frequência, por isso links do LinkedIn **nunca saem do site por teste de resposta**: só saem quando o site oficial da empresa deixa de citá-los.

Campos escritos por pessoas em `empresas.yaml` também são testados, mas **não são apagados pelo bot**: viram um aviso na issue semanal de exceções (seção 6).

## 6. Disjuntores e o papel da pessoa

A pessoa deixa de ser revisora e passa a ser **acionada só quando algo foge do normal**. A publicação para e o sistema abre uma issue quando:

- a checagem de privacidade encontra qualquer padrão de dado pessoal (já existe);
- o diretório cai mais de 10% (já existe);
- uma execução quer **mudar mais de 15% das empresas** de uma vez (novo);
- mais de 30% dos links publicados falham na mesma semana, sinal de problema na rede do runner e não nas empresas (novo).

Quando um disjuntor dispara, o site continua no ar com a última versão boa. Uma única issue, **"Exceções da semana"**, reúne os disparos, as falhas da execução e os avisos sobre campos humanos quebrados. Se não houver nada, nenhuma issue é aberta.

O canal público de pedidos continua igual: correções e remoções seguem manuais, porque são raras e uma remoção automática permitiria que alguém tirasse uma concorrente do site. O formulário de pedidos ganha a opção **"não quero ser citada nas publicações da MangueStack"** (seção 8.5).

## 7. Aba "O que há de novo"

Nova página em `/novidades`, no menu ao lado de "Empresas" e "Sobre", com duas trilhas numa mesma linha do tempo, da mais recente para a mais antiga.

### 7.1 Novidades do site

Geradas no build a partir dos commits `feat(web)` e `feat(dados)` que entraram na `main`:

> **dd/mm/aaaa · Site** · Nova página de apoio em /apoie

- Não exige arquivo manual: o título do commit já é a frase publicada.
- A única disciplina é escrever o título do PR pensando em quem visita o site.
- Um commit pode ficar fora da página com a marca `[interno]` no título.

### 7.2 Novidades dos dados

Geradas a cada execução comparando a coleta nova com a anterior, que o workflow já baixa:

> **dd/mm/aaaa · Dados** · Chegaram ao diretório: Empresa A, Empresa B e mais 4 · Ganharam o selo de verificada: 11 empresas · Novas páginas de vagas: Empresa C, Empresa D, Empresa E, Empresa F

- **Boas notícias citam as empresas pelo nome**, com link para a página de cada uma: chegada ao diretório, selo de verificada, nova página de vagas. É o crédito que dá visibilidade a elas.
- **Saídas aparecem só como número** ("2 links saíram por estarem fora do ar", "1 empresa saiu do diretório"). Nenhuma empresa é exposta pelo nome por algo negativo.
- O histórico fica em `data/novidades.json`, publicado com o site e acumulado a cada execução (baixa o anterior, acrescenta a semana, publica). Segue o princípio "nenhum dado no git".
- Se o arquivo publicado se perder, a trilha de dados recomeça e a trilha do site é refeita pelo git; nenhuma das duas trava a publicação.
- Uma semana sem mudanças não gera entrada.

## 8. Crédito às empresas e visibilidade

O repositório é público, mas um projeto independente só é encontrado se circular onde o público está. Para a MangueStack, esse lugar é o LinkedIn. A estratégia é simples: **cada semana, o site gera motivos concretos para as empresas e as pessoas compartilharem**, e cada compartilhamento traz gente de volta ao hub.

### 8.1 Crédito na página da empresa

- Os links e o selo mostram que vieram **da própria empresa**: "Informações publicadas pela [Empresa] no site oficial".
- Um convite visível para a empresa: "Esta é a sua empresa? Confira os dados, peça correções ou use o selo da MangueStack." O pedido de correção transforma o erro silencioso (seção 2.1) em algo que a própria empresa tem interesse em consertar.
- O Porto Digital continua citado como fonte em todas as páginas que usam o diretório, sem sugerir parceria ou vínculo oficial (princípio 5).

### 8.2 Páginas que aparecem bem no LinkedIn

Hoje, qualquer link da MangueStack compartilhado no LinkedIn aparece com o mesmo título genérico, "MangueStack", e sem imagem: o robô do LinkedIn não roda JavaScript e só vê o `index.html` padrão. Isso foi conferido com a página `/empresas/2864`.

O build passa a gerar:

- um HTML estático por empresa (`/empresas/:id/index.html`) com título, descrição e imagem próprios, por exemplo **"Acumuladores Moura no MangueStack"**;
- uma imagem de compartilhamento por empresa (1200×627), com o logo, o nome e a identidade visual da MangueStack, gerada no build e sem serviço pago;
- o mesmo para `/novidades`, com a imagem resumindo a semana.

O site continua funcionando como hoje para quem navega: esses arquivos só mudam o que o LinkedIn, o WhatsApp e os buscadores enxergam.

### 8.3 Post semanal pronto

A cada execução com novidades, o resumo do workflow traz um post pronto para o LinkedIn:

- texto curto com os destaques da semana, no tom da MangueStack;
- a lista das empresas citadas, para marcar as **páginas de empresa** delas no LinkedIn (nunca pessoas);
- link para `/novidades` com `?utm_source=linkedin&utm_campaign=semana-aaaa-mm-dd`, que identifica a campanha sem identificar ninguém;
- a imagem da semana (seção 8.2) para anexar.

**A publicação no LinkedIn continua manual** (cerca de 1 minuto por semana). Publicar automaticamente pela API do LinkedIn exige aprovação de um aplicativo e tokens que expiram a cada 60 dias, o que traria manutenção de volta. E uma publicação no perfil de alguém deve continuar sendo decisão dessa pessoa.

Empresas marcadas costumam compartilhar quando aparecem de forma positiva. É assim que o alcance cresce sem anúncio.

### 8.4 Selo "Estamos no MangueStack"

Um selo em SVG, nas cores da identidade, que a empresa pode colocar na página de carreiras ou no site, com link para a página dela no hub:

- a página da empresa oferece o código pronto para copiar;
- cada selo instalado é um link de volta para a MangueStack, o que ajuda os buscadores a encontrá-la;
- o selo não diz "verificada" nem "parceira": só "Estamos no MangueStack", para não sugerir aval.

### 8.5 Limites do crédito

- Só empresas são citadas, marcadas ou creditadas. Nunca fundadores, sócios ou funcionários, mesmo que sejam figuras públicas.
- Só fatos positivos ou neutros citam nomes (seção 7.2).
- Uma empresa pode pedir para não ser citada nas novidades e no post semanal, sem sair do diretório. O pedido entra em `curadoria/empresas.yaml` como `citar: false`.
- Nada no crédito sugere que a MangueStack fala pelo Porto Digital ou pelas empresas.

### 8.6 Repositório no GitHub

O repositório é público, mas não tem tópicos, endereço do site nem imagem de prévia. Sugestões que custam minutos:

- tópicos: `recife`, `porto-digital`, `dados-abertos`, `open-data`, `pernambuco`, `ecossistema-de-tecnologia`;
- o endereço do site no campo "Website" do repositório;
- imagem de prévia (Social preview) com a identidade da MangueStack;
- capturas do site no README, logo no início.

## 9. Ordem de execução

Cada etapa vira uma branch e um PR:

1. **Motor de decisão.** Evolui o PR #18: troca o PR de revisão pelo "omite e tenta de novo", cria `automatica.yaml`, aplica as regras da seção 4 com o filtro de crédito e a descoberta de campos faltantes, e separa a fonte na página da empresa.
2. **Autocorreção e disjuntores.** Recheca os links com a regra de erros definitivos, controla as semanas seguidas de falha, adiciona os limites novos e a issue "Exceções da semana".
3. **Aba "O que há de novo".** Gera `novidades.json` no pipeline, lê os commits no build, cria a página `/novidades` com o crédito às empresas e a opção `citar: false`.
4. **Visibilidade.** Páginas estáticas e imagens de compartilhamento, post semanal pronto no resumo do workflow, selo para as empresas e convite na página da empresa.

As melhorias do repositório (seção 8.6) podem ser feitas a qualquer momento, fora dessa ordem.

## 10. Critérios de aceitação

- [ ] Uma execução semanal completa roda do início ao fim sem nenhuma ação humana.
- [ ] Nenhum PR de revisão é aberto; campos ambíguos são omitidos e tentados de novo.
- [ ] Cada campo aprovado cumpre as regras da seção 4, verificadas por teste.
- [ ] Um LinkedIn, CNPJ ou página de vagas que só aparece num bloco de crédito de agência nunca é aprovado (teste com página de exemplo).
- [ ] Um LinkedIn sem o nome da empresa no endereço nunca é aprovado sozinho.
- [ ] O bot só altera `curadoria/automatica.yaml`; `empresas.yaml` e `ignorar.yaml` só mudam por PR de pessoa.
- [ ] Uma correção em `empresas.yaml` sempre vence o que está em `automatica.yaml`.
- [ ] Um link que dá erro definitivo duas semanas seguidas sai do site sem intervenção; um link que só recusa o robô continua no site.
- [ ] A página da empresa mostra se cada dado veio da verificação automática ou da curadoria.
- [ ] Cada disjuntor trava a publicação e abre a issue "Exceções da semana", verificado por teste.
- [ ] A aba "O que há de novo" mostra as duas trilhas, cita pelo nome só boas notícias, funciona no celular e respeita "reduzir movimento".
- [ ] Um link de empresa compartilhado no LinkedIn mostra o nome e a imagem da empresa, não o título genérico.
- [ ] O post semanal cita só páginas de empresa e respeita `citar: false`.
- [ ] Nenhum arquivo publicado ou commitado contém dado de pessoa (checagem automática e teste).
- [ ] Custo continua zero: a execução cabe na cota gratuita do Actions e não usa serviço pago.

## 11. Fora do escopo

- **IA para julgar casos ambíguos.** Um modelo de linguagem poderia decidir, por exemplo, se "Viação Progresso" é a razão social da "Borabus" e aumentar a cobertura, mas tem custo por execução e vai contra o princípio de custo zero. Reavaliar depois de 2 meses, quando soubermos quantos campos ficam omitidos.
- **Publicação automática no LinkedIn.** Segue manual (seção 8.3).
- **Remoção automática por pedido público.** Segue manual (seção 6).
- **Medição de visitas.** A Proposta 001 deixa de fora qualquer coleta de dados de quem visita. Medir o alcance (por exemplo, com uma ferramenta sem cookies e só com totais agregados) pede decisão própria (seção 12).
- **Descoberta de empresas fora do Porto Digital** a partir do cadastro da Prefeitura: proposta própria, porque mexe com a regra de que empresas individuais só vêm do diretório, da curadoria ou de pedidos.
- **Vagas abertas (Fase 2).** As páginas de vagas aprovadas aqui são a base dela.

## 12. Decisões que preciso de você

1. **Na dúvida, omitir.** Prefere omitir (site com menos dados, nunca errado) ou publicar com um aviso de "não verificado"? (Recomendado: omitir.)
2. **Limites dos disjuntores.** 15% de empresas mudando e 30% de links falhando por execução. (Recomendado começar assim e ajustar com o histórico.)
3. **Pedidos de remoção.** Manter manuais, com prazo de 2 dias úteis. (Recomendado.)
4. **PR #18.** Não fazer o merge como está e evoluí-lo na etapa 1 desta proposta, para o fluxo com PR de revisão nunca chegar à `main`. (Recomendado.)
5. **Nome da aba.** "O que há de novo" no título da página e "Novidades" no menu, por caber melhor no celular.
6. **Perfil que publica.** O post semanal sai do seu perfil pessoal ou de uma página "MangueStack" no LinkedIn? Uma página própria reforça a identidade independente; o perfil pessoal tem mais alcance no começo. (Recomendado: começar pelo perfil pessoal e criar a página quando houver público.)
7. **Medição de alcance.** Manter sem nenhuma medição, como hoje, ou abrir exceção para totais agregados sem cookies? (Recomendado: começar só com os parâmetros de campanha nos links e decidir depois.)
8. **Repositório.** Quer que eu aplique os tópicos e o endereço do site no GitHub (seção 8.6)? É uma mudança de configuração do repositório e só faço com o seu sim.
