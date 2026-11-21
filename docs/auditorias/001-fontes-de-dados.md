# MangueStack · Auditoria 001 — Fontes de dados e técnica de coleta

> Data: 2026-11-21 · Alimenta: [Proposta 001](../propostas/001-fase-1-conhecer-e-conectar.md)

## 1. Pergunta

As APIs públicas são uma boa base, mas podem estar desatualizadas ou deixar empresas de fora. **Qual é a melhor forma de coletar, organizar e mostrar os dados das empresas hoje?**

## 2. Fontes avaliadas

Cada fonte foi testada nesta data, exceto onde está marcado "não verificado".

| Fonte | O que oferece | Atualização | Limites encontrados | Dados pessoais | Licença |
|---|---|---|---|---|---|
| **Prefeitura do Recife: empresas ativas** (API do portal de dados) | Todas as empresas inscritas no município: CNAE, bairro, data de abertura | Mensal (última: 03/11/2026) | Só quem é contribuinte em Recife. Não diz o que a empresa faz além do CNAE. | **Sim**: nome e CPF de MEI, endereço. Exige pedir só as colunas seguras. | ODbL |
| **Prefeitura do Recife: empresas inativas** | Empresas encerradas, **com data de encerramento** | Mensal (última: 03/11/2026) | Mesmo recorte da anterior | Sim, as mesmas colunas | ODbL |
| **Diretório de embarcadas do Porto Digital** (API pública do site deles) | Nome, logo, descrição, área e tipo | Contínua | **438 empresas, contra 541 informadas pelo próprio Porto Digital.** 90% são startups. Não traz CNPJ, site nem LinkedIn. Acesso não oficial, pode mudar sem aviso. | Não, nas colunas usadas hoje | Não informada |
| **Receita Federal: CNPJ em dados abertos** (arquivos completos) | Todo o Brasil: CNAE principal e secundários, situação cadastral, município | Mensal | Vários GB por mês. O endereço de download **não respondeu daqui** (não verificado). Desde jul/2026 existem **CNPJs com letras** (alfanuméricos). | **Sim**: sócios, CPF de MEI e endereço | Dados públicos do governo |
| **BrasilAPI: consulta de um CNPJ** | Situação, CNAE, município e data de início de uma empresa por vez | Espelha a Receita | Uma consulta por empresa, com limite de uso. Serviço comunitário, sem garantia. Respondeu em 0,7 s. | **Sim**: lista de sócios (`qsa`), que deve ser descartada | Comunitário |
| **Relatórios do Porto Digital** | Totais oficiais: empresas embarcadas, colaboradores, faturamento | Anual | Só números totais, revisão manual | Não | Citação com fonte |
| **Curadoria própria** | Site, LinkedIn da empresa, página de vagas e o CNPJ de cada embarcada | Quando revisada | Cresce aos poucos, depende de trabalho humano | Não, por regra | Própria |
| **Pedidos das empresas** (futuro) | Inclusão e correção pedidas pela própria empresa | Contínua | Precisa de revisão antes de publicar | Só dados de empresa | Própria |
| **LinkedIn** | — | — | **Descartado**: os termos de uso proíbem coleta automática | — | — |

Fontes: [Portal de Dados Abertos do Recife](https://dados.recife.pe.gov.br), [Repositório de dados da Receita Federal](https://www.gov.br/receitafederal/dados), [Receita: primeiro CNPJ alfanumérico](https://www.gov.br/receitafederal/pt-br/assuntos/noticias/2026/julho/receita-federal-gera-o-primeiro-cnpj-em-formato-alfanumerico).

## 3. O que as medições mostram

Comparação feita localmente, só com contagens, sem gravar nenhum dado:

| Medição | Resultado | O que significa |
|---|---|---|
| Empresas no diretório × total oficial do Porto Digital | 438 × 541 | Cerca de **100 embarcadas não aparecem** no diretório público. |
| Embarcadas encontradas no cadastro da Prefeitura pelo nome | 269 de 436 (**62%**) | Nomes fantasia e razões sociais divergem. Cruzar por nome é fraco; o elo confiável é o CNPJ. |
| Embarcadas classificadas como TI (CNAE 62 ou 63) na Prefeitura | 168 de 436 (**39%**) | Muitas empresas de tecnologia estão registradas como educação, saúde, finanças etc. **Contar "empresas de TI" só pelo CNAE subestima o ecossistema.** |
| Empresas inativas disponíveis, com data de encerramento | 110 mil registros | Permite medir **crescimento real** (aberturas menos encerramentos), e não só empresas que sobreviveram. |

## 4. Diagnóstico

Nenhuma fonte é completa, e cada uma responde a uma pergunta diferente:

- **"Quantas empresas de tecnologia existem e onde?"**: a Prefeitura (ativas e inativas) responde melhor, mas com o limite do CNAE.
- **"Quem faz parte do ecossistema do Porto Digital?"**: o diretório responde, mas está incompleto.
- **"Como falo com essa empresa?"**: nenhuma fonte pública responde. Só a curadoria.
- **"Essa empresa ainda existe?"**: a Prefeitura e a Receita respondem, desde que se saiba o CNPJ.

Por isso, a coleta precisa ser **híbrida**: várias fontes, cada uma usada para o que faz melhor, ligadas pelo CNPJ e sempre mostrando de onde veio cada informação.

## 5. Modelo híbrido recomendado

### 5.1 Três camadas

| Camada | Fontes | Para que serve | Como aparece no site |
|---|---|---|---|
| **1. Panorama** (números) | Prefeitura ativas e inativas; relatórios do Porto Digital | Totais, bairros, crescimento | Só agregados. **Nunca lista empresas individualmente a partir do cadastro**, porque ele inclui MEIs, que são pessoas físicas. |
| **2. Diretório** (empresas) | Diretório do Porto Digital + curadoria + pedidos das empresas | Lista pesquisável e página de cada empresa | Cada empresa listada é uma organização identificada, nunca uma pessoa. |
| **3. Verificação** | Prefeitura e BrasilAPI, consultadas pelo CNPJ que a curadoria informa | Confirmar que a empresa está ativa, onde fica e o CNAE | Selo "verificada em dd/mm" na página da empresa |

### 5.2 Uma ficha por empresa, com a origem de cada campo

```
empresa
  id                  → diretório do Porto Digital, ou curadoria para quem não está nele
  nome, logo, descrição, área   → Porto Digital  (fonte + data)
  cnpj                → curadoria  (conferido na BrasilAPI)
  situação, bairro, cnae        → Prefeitura ou BrasilAPI, pelo CNPJ  (fonte + data)
  site, linkedin, vagas         → curadoria  (revisado em dd/mm)
  origem              → "porto-digital" | "curadoria" | "pedido-da-empresa"
```

Na página da empresa, uma linha discreta mostra, por exemplo: *"Fontes: diretório do Porto Digital (nov/2026) · Prefeitura do Recife (nov/2026) · curadoria MangueStack (revisada em 18/11/2026)"*.

### 5.3 Como preencher as lacunas

- **Empresas que faltam no diretório (~100):** entram pela curadoria e por pedidos das próprias empresas, com a origem marcada.
- **Empresas de tecnologia fora do CNAE 62/63:** o panorama passa a mostrar dois números com definição clara: *"empresas de TI (CNAE 62 e 63)"* e *"empresas do ecossistema (embarcadas, de qualquer área)"*.
- **Ligação entre fontes:** pelo CNPJ informado na curadoria, não pelo nome.

### 5.4 Quando uma fonte falha ou fica velha

| Situação | O que o pipeline faz |
|---|---|
| Uma fonte não responde | Usa a **última versão boa** guardada no cache do GitHub Actions (nunca no git) e mostra a data dela no site |
| A Prefeitura passa mais de 45 dias sem atualizar | Publica normalmente, mas o site avisa "dados de [mês]" |
| O diretório perde mais de 10% das empresas de uma vez | **Não publica** a mudança e mantém a versão anterior, porque provavelmente é erro na fonte. Registra o alerta no log. |
| A checagem de privacidade encontra dado pessoal | Para tudo. Nada é publicado. |

## 6. Técnica de coleta

| Técnica | Prós | Contras | Recomendação |
|---|---|---|---|
| **API com filtro de colunas** (Prefeitura, diretório) | Leve, rápida, só traz o necessário | Depende da API existir e se manter | **Usar como base** |
| **Arquivos completos** (Receita) | Cobertura nacional e CNAEs secundários | Vários GB, traz dados pessoais junto | **Deixar para depois.** Reavaliar no painel da Fase 3, num processo mensal separado que descarta tudo o que não for agregado. |
| **Consulta por CNPJ** (BrasilAPI) | Ótima para conferir uma lista conhecida | Uma por vez, com limite | **Usar só na verificação** da curadoria, com intervalo entre consultas e descartando a lista de sócios |
| **Raspagem de sites** (LinkedIn, sites de empresas) | — | Fere termos de uso, frágil | **Não usar** |
| **Curadoria e pedidos das empresas** | Preenche o que nenhuma fonte tem | Exige revisão humana | **Usar**, com regras automáticas (só páginas de empresa, só `https`) |

## 7. Pontos de atenção

- **Licença ODbL da Prefeitura:** pede atribuição e que bases derivadas sejam compartilhadas sob a mesma licença. Na prática: citar a fonte no site e publicar os agregados derivados sob ODbL. Vale confirmar a leitura com alguém de jurídico; não é aconselhamento legal.
- **CNPJ com letras:** desde julho de 2026 existem CNPJs alfanuméricos. O código deve tratar CNPJ sempre como texto e validar no formato novo, nunca como número.
- **Diretório do Porto Digital:** o acesso não é oficial. Vale buscar um canal oficial com eles quando o projeto estiver no ar.
- **BrasilAPI:** é um serviço comunitário. Se sair do ar, a verificação pausa sem derrubar o resto do pipeline.

## 7.1 Atualização: API da Prefeitura defasada

Na implementação, a API de consulta da Prefeitura devolveu 3.765 linhas de TI, contra 4.042 no arquivo CSV do mesmo recurso: 3.533 empresas únicas contra 3.747 (−5,7%). Decisão: o pipeline lê o **arquivo completo em fluxo**, guardando só as colunas permitidas, e usa a API apenas como reserva, com aviso no site quando isso acontece.

## 8. O que muda na Proposta 001

1. Extração da Prefeitura inclui as **empresas inativas** (só CNAE, bairro, data de abertura e data de encerramento).
2. Curadoria ganha o campo **`cnpj`**, conferido na BrasilAPI.
3. Toda informação publicada carrega **fonte e data**.
4. Pipeline ganha **cache da última versão boa** e as regras de segurança da seção 5.4.
5. Regra explícita: **empresas individuais só aparecem a partir do diretório, da curadoria ou de pedidos das empresas**, nunca a partir do cadastro da Prefeitura.
6. Panorama separa "empresas de TI (CNAE)" de "empresas do ecossistema".
7. Pedidos de inclusão e correção pelas empresas entram como **etapa futura**, depois do lançamento.
