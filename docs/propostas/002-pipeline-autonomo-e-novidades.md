# MangueStack · Proposta 002 — Pipeline autônomo e "O que há de novo"

> Status: **em revisão** · Ciclo: inovar → planejar → melhorar → consolidar
> Depende de: [Proposta 001](001-fase-1-conhecer-e-conectar.md) · Baseada em: [Auditoria 002 — curadoria piloto](../auditorias/002-curadoria-piloto.md)
> Evolui: PR #18 (curadoria semanal híbrida)

## 1. Objetivo

A MangueStack precisa se manter atualizada **sem depender de uma pessoa**. Quem mantém o projeto tem curso, faculdade e estágio, e não pode revisar curadoria toda semana. Esta proposta leva o pipeline do modelo "a máquina sugere, a pessoa aprova" para o modelo **"a máquina coleta, verifica, aprova e se corrige; a pessoa só cuida de exceções"**.

Também cria a aba **"O que há de novo"**, que conta a quem visita o que mudou no site e nos dados. Ela funciona ainda como registro público de tudo o que o sistema decidiu sozinho.

| Entrega | Resultado |
|---|---|
| **Aprovação autônoma** | Cada campo da curadoria é aprovado ou descartado por regras, sem PR de revisão |
| **Autocorreção** | Links já publicados são testados toda semana e saem do site quando morrem |
| **Disjuntores** | Mudanças fora do normal travam a publicação e abrem uma issue |
| **"O que há de novo"** | Nova aba com as novidades do site e dos dados, gerada sem trabalho manual |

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

O princípio que sustenta isso: **tudo vem do site oficial da própria empresa**. Se a empresa publica um único LinkedIn `/company/` no próprio site, é ela quem está dizendo qual é o dela. O sistema não interpreta, só transcreve o que a empresa afirma sobre si.

## 3. Como vai funcionar

```
GitHub Actions (toda segunda e manualmente)
  1. coletar      → diretório do Porto Digital, Prefeitura, BrasilAPI (como hoje)
  2. descobrir    → varre o site oficial das empresas sem curadoria ou com campos faltando
  3. decidir      → aprova ou descarta cada campo pelas regras da seção 4
  4. rechecar     → testa todos os links já publicados (seção 5)
  5. disjuntores  → privacidade, queda brusca e limite de mudanças (seção 6)
  6. registrar    → commit do bot em curadoria/automatica.yaml + novidades da semana
  7. publicar     → build e deploy no Cloudflare Pages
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
| **LinkedIn** | O site cita um único `/company/`; ou cita vários e só um tem no endereço uma palavra marcante do nome da empresa | Omite |
| **Página de vagas** | Responde, e fica no domínio da empresa ou numa plataforma conhecida (Gupy, Solides, InHire…) com o nome da empresa no endereço | Omite |
| **CNPJ e selo de verificada** | Formato e dígito válidos, situação ativa, não é MEI nem empresário individual, e a razão social **ou** o nome fantasia confere com o nome | Omite o CNPJ, mantém os outros campos |

Regras que não mudam:
- Nenhum CPF, nome de sócio, e-mail ou telefone é guardado; a lista de sócios da BrasilAPI é descartada na leitura.
- Um CNPJ que aparece em duas empresas não é aprovado para nenhuma.
- Todo link precisa de `https://`; perfil pessoal (`/in/`) nunca é aceito.
- Tudo o que a curadoria já valida na CI vale também para `automatica.yaml`.

Campos omitidos voltam a ser procurados na semana seguinte. Um campo omitido em **8 semanas seguidas** para de ser procurado por 3 meses, para não gastar consultas à toa.

### 4.1 Empresas já curadas

Hoje a ferramenta de sugestão pula qualquer empresa que já está na curadoria. No modelo novo, a descoberta procura **os campos que faltam**: uma empresa que entrou só com LinkedIn ganha a página de vagas quando passar a publicar uma.

## 5. Autocorreção

Toda semana, cada link publicado (site, LinkedIn, página de vagas) é testado de novo, e o CNPJ continua sendo rechecado na Receita:

| Situação | O que acontece |
|---|---|
| Link falhou 1 semana | Fica no site, marcado como pendente no registro interno |
| Link falhou 2 semanas seguidas | Sai do site automaticamente e entra nas novidades da semana |
| Link voltou a responder | Volta na próxima descoberta, pelas regras da seção 4 |
| CNPJ baixado ou virou MEI | Empresa ocultada na hora, como já acontece hoje |

Campos escritos por pessoas em `empresas.yaml` também são testados, mas **não são apagados pelo bot**: viram um aviso na issue semanal de exceções (seção 6).

## 6. Disjuntores e o papel da pessoa

A pessoa deixa de ser revisora e passa a ser **acionada só quando algo foge do normal**. A publicação para e o sistema abre uma issue quando:

- a checagem de privacidade encontra qualquer padrão de dado pessoal (já existe);
- o diretório cai mais de 10% (já existe);
- uma execução quer **mudar mais de 15% das empresas** de uma vez (novo);
- mais de 30% dos links publicados falham na mesma semana, sinal de problema na rede do runner e não nas empresas (novo).

Quando um disjuntor dispara, o site continua no ar com a última versão boa. Uma única issue, **"Exceções da semana"**, reúne os disparos, as falhas da execução e os avisos sobre campos humanos quebrados. Se não houver nada, nenhuma issue é aberta.

O canal público de pedidos continua igual: correções e remoções seguem manuais, porque são raras e uma remoção automática permitiria que alguém tirasse uma concorrente do site.

## 7. Aba "O que há de novo"

Nova página em `/novidades`, no menu ao lado de "Empresas" e "Sobre", com duas trilhas numa mesma linha do tempo, da mais recente para a mais antiga.

### 7.1 Novidades do site

Geradas no build a partir dos commits `feat(web)` e `feat(dados)` que entraram na `main`:

> **27/11/2026 · Site** · Nova página de apoio em /apoie

- Não exige arquivo manual: o título do commit já é a frase publicada.
- A única disciplina é escrever o título do PR pensando em quem visita o site.
- Um commit pode ficar fora da página com a marca `[interno]` no título.

### 7.2 Novidades dos dados

Geradas a cada execução comparando a coleta nova com a anterior, que o workflow já baixa:

> **01/12/2026 · Dados** · 6 empresas novas no diretório · 11 ganharam o selo de verificada · 4 páginas de vagas novas · 2 links saíram por estarem fora do ar · 1 empresa saiu do diretório

- Cada número abre a lista das empresas, com link para a página de cada uma.
- O histórico fica em `data/novidades.json`, publicado com o site e acumulado a cada execução (baixa o anterior, acrescenta a semana, publica). Segue o princípio "nenhum dado no git".
- Se o arquivo publicado se perder, a trilha de dados recomeça e a trilha do site é refeita pelo git; nenhuma das duas trava a publicação.
- Uma semana sem mudanças não gera entrada.

## 8. Ordem de execução

Cada etapa vira uma branch e um PR:

1. **Motor de decisão.** Evolui o PR #18: troca o PR de revisão pelo "omite e tenta de novo", cria `automatica.yaml`, aplica as regras da seção 4 e a descoberta de campos faltantes.
2. **Autocorreção e disjuntores.** Recheca os links, controla as semanas seguidas de falha, adiciona os limites novos e a issue "Exceções da semana".
3. **Aba "O que há de novo".** Gera `novidades.json` no pipeline, lê os commits no build e cria a página `/novidades`.

## 9. Critérios de aceitação

- [ ] Uma execução semanal completa roda do início ao fim sem nenhuma ação humana.
- [ ] Nenhum PR de revisão é aberto; campos ambíguos são omitidos e tentados de novo.
- [ ] Cada campo aprovado cumpre as regras da seção 4, verificadas por teste.
- [ ] O bot só altera `curadoria/automatica.yaml`; `empresas.yaml` e `ignorar.yaml` só mudam por PR de pessoa.
- [ ] Uma correção em `empresas.yaml` sempre vence o que está em `automatica.yaml`.
- [ ] Um link que falha duas semanas seguidas sai do site sem intervenção.
- [ ] Cada disjuntor trava a publicação e abre a issue "Exceções da semana", verificado por teste.
- [ ] A aba "O que há de novo" mostra as duas trilhas, funciona no celular e respeita "reduzir movimento".
- [ ] Nenhum arquivo publicado ou commitado contém dado de pessoa (checagem automática e teste).
- [ ] Custo continua zero: a execução cabe na cota gratuita do Actions e não usa serviço pago.

## 10. Fora do escopo

- **IA para julgar casos ambíguos.** Um modelo de linguagem poderia decidir, por exemplo, se "Viação Progresso" é a razão social da "Borabus" e aumentar a cobertura, mas tem custo por execução e vai contra o princípio de custo zero. Reavaliar depois de 2 meses, quando soubermos quantos campos ficam omitidos.
- **Remoção automática por pedido público.** Segue manual (seção 6).
- **Descoberta de empresas fora do Porto Digital** a partir do cadastro da Prefeitura: proposta própria, porque mexe com a regra de que empresas individuais só vêm do diretório, da curadoria ou de pedidos.
- **Vagas abertas (Fase 2).** As páginas de vagas aprovadas aqui são a base dela.

## 11. Decisões que preciso de você

1. **Na dúvida, omitir.** Prefere omitir (site com menos dados, nunca errado) ou publicar com um aviso de "não verificado"? (Recomendado: omitir.)
2. **Limites dos disjuntores.** 15% de empresas mudando e 30% de links falhando por execução. (Recomendado começar assim e ajustar com o histórico.)
3. **Pedidos de remoção.** Manter manuais, com prazo de 2 dias úteis. (Recomendado.)
4. **PR #18.** Não fazer o merge como está e evoluí-lo na etapa 1 desta proposta, para o fluxo com PR de revisão nunca chegar à `main`. (Recomendado.)
5. **Nome da aba.** "O que há de novo" no título da página e "Novidades" no menu, por caber melhor no celular.
