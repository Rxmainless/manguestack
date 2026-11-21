# MangueStack · Proposta 000 — Fase 0: propósito e identidade

> Status: **concluída em 2026-11-21** · Ciclo: inovar → planejar → melhorar → consolidar
> Origem: renascimento do projeto "dash-digital" (arquivado, privado)

## 1. Por que o projeto existe

Hoje, para entender o ecossistema de tecnologia do Recife, uma pessoa precisa juntar
peças espalhadas: o diretório do Porto Digital, os dados abertos da Prefeitura,
o LinkedIn de cada empresa, as páginas de carreira e notícias soltas.

**O projeto junta essas peças num só lugar, aberto e gratuito, para quem quer entrar,
crescer ou contratar no setor de tecnologia do Recife.**

É um projeto **independente**: usa dados públicos e oficiais, mas não fala em nome
do Porto Digital nem da Prefeitura.

## 2. Para quem

| Público | O que procura |
|---|---|
| Devs iniciantes | Quais empresas existem, o que fazem, onde mandar currículo, por onde começar |
| Devs experientes | Quem está contratando, quais áreas crescem, para onde o mercado vai |
| Recrutadores e empresas | Como o ecossistema está distribuído e como ser encontrado por talentos |
| Estudantes e universidades | Retrato do mercado local para orientar formação e carreira |

## 3. A jornada: conhecer → aprender → descobrir → adaptar

A evolução de quem chega no setor não é um único problema, é um caminho. Cada etapa
vira uma área do produto:

| Etapa | Pergunta do usuário | Área do produto | Fase prevista |
|---|---|---|---|
| **Conhecer** | "Quais empresas existem e o que fazem?" | Diretório pesquisável de empresas | Fase 1 |
| **Aprender** | "Como o setor está crescendo? Que áreas estão em alta?" | Dashboard do ecossistema | Fase 3 |
| **Descobrir** | "Quem está contratando agora?" | Vagas abertas, com link para a vaga original | Fase 2 |
| **Adaptar** | "Como chego nessa empresa?" | Página oficial e LinkedIn da empresa (nunca de pessoas) | Fase 1 |

Cada fase será proposta, revisada e testada com uso real antes de ser consolidada.

## 4. Princípios (não negociáveis)

1. **Privacidade desde o desenho (LGPD).** O projeto publica dados de empresas, nunca de
   pessoas. Nada de CPF, nome de pessoa física, endereço residencial ou perfil pessoal.
   Só se guarda e se publica o que será exibido: colunas com dados pessoais são descartadas na leitura e nunca vão para disco, git ou site.
2. **Dados abertos e rastreáveis.** Todo número mostra de onde veio e quando foi atualizado.
   Estimativas são chamadas de estimativas.
3. **Custo zero para operar e para usar.** Site estático no Cloudflare Pages, atualização
   automática pelo GitHub Actions.
4. **Nenhum dado no git.** O repositório guarda código; os dados são gerados e publicados
   pelo pipeline.
5. **Independência.** Nome e identidade próprios, sem sugerir vínculo oficial.

## 5. Identidade visual

**Direção (revisada em 2026-11-21):** calorosa e profissional, vinda do Recife para o
povo do Recife. Um hub que junta informação e tecnologia do ecossistema e transmite
profissionalismo e possibilidades. A primeira versão, com estética de terminal, foi
descartada por parecer "de jogo ou de série": o terminal fica só como detalhe pontual.

- **Tipografia:** Bricolage Grotesque (títulos e números: calorosa, com personalidade)
  e Inter (textos e interface: legível e profissional).
- **Paleta, inspirada no casario do Recife Antigo:** areia `#FAF6EF` (fundo), mangue
  escuro `#1E2B26` (texto e faixas), verde-mangue `#1F7A5A` (ação principal), azul-maré
  `#2A6F97` (dados), terracota `#B34E28` (vagas e destaques), ocre `#E3A73B` (ilustração).
  As cores de texto e botão passam no contraste 4,5:1.
- **Elementos do Recife:** a faixa do casario colorido da Rua do Bom Jesus, o traço das
  pontes (conexão) e as ondas da maré e do mangue (um setor vivo). Desenho plano, não foto.
- **Símbolo:** a ponte sobre a maré, com a linha dourada do sol no Capibaribe.
- **Voz:** calorosa, profissional e honesta com os dados.

Protótipo em revisão: canvas "MangueStack — protótipo" (privado).

## 6. Nome

Padrão escolhido: **referência do Recife + termo de programação**. Critérios: curto,
fácil de falar e digitar, que funcione em contexto de terminal e **não derive de
"Porto Digital"**.

**Nome escolhido (2026-11-21): MangueStack.** Em terminal: `~/manguestack $`.

Final considerada:

| Nome | Ideia | Disponibilidade | Ressalva |
|---|---|---|---|
| **MangueStack** | O mangue (berço de vida, manguebeat) + o ecossistema em camadas | GitHub, `.com`, `.com.br` e `.dev` aparentemente livres | — |
| **MangueCode** | O mangue + o código | `manguecode.com` e usuário GitHub ocupados | Jogo educativo "Mangue Code" (SBGames 2017) |

Descartados: CaisDev (colide com a incubadora C.A.I.S. do Porto Digital), DevBeat
(genérico), CodeInRec (menos regional). Outras ideias registradas: MarcoZero.dev,
BaqueDev, CapibaCode, FrevoStack, ArrecifeDev.

Antes de fechar: confirmar o domínio no registrador (Registro.br para `.com.br`) e o
subdomínio `*.pages.dev` ao criar o projeto no Cloudflare.

## 7. Fora do escopo da Fase 0

- Código novo, pipeline ou deploy (começa na Fase 1, a partir do código portado).
- Escolha de fontes de vagas (Fase 2).

## 8. Fase 0 está concluída quando

- [x] Propósito e público aprovados (seções 1 a 3).
- [x] Princípios aprovados (seção 4).
- [x] Nome escolhido: **MangueStack** (falta confirmar domínio no registrador, se desejado).
- [x] Protótipo visual aprovado: home com o sistema de movimento "a ponte se constrói".
- [x] Repositório novo criado do zero com o nome escolhido, contendo esta proposta.

## 9. Decisões tomadas durante a Fase 0

- **Estrutura do site.** A home é um "sobre nós": propósito, identidade do Recife e tecnologia, sem gráficos. O painel visual do mercado e a listagem das empresas ficam numa página própria.
- **Identidade visual.** Calorosa e profissional, do Recife para o povo do Recife. A primeira versão com estética de terminal foi descartada ("parece jogo ou série"); o terminal não entra mais.
- **Imagens.** Fotos reais do Recife, com licença aberta (CC0 ou CC BY), sem pessoas identificáveis e sem marcas do Porto Digital. Ilustrações 3D geradas foram descartadas por parecerem "dominadas por IA"; o 3D só entra como tratamento de imagens reais.
- **Sistema de movimento: "a ponte se constrói".** O logo é a única assinatura. A abertura constrói o símbolo e ele assenta no cabeçalho (só na primeira visita). Cada peça do símbolo vira uma transição de foto: quadrado (janela, Recife Antigo), arco (máscara, Marco Zero) e maré (varredura, ponte à noite). O resto da página usa poucas variações: título em cascata, manifesto que acende com a rolagem e sublinhado em onda nos links. Duas curvas: `expo.out` nas entradas e cúbica in-out no que acompanha a rolagem. Tudo respeita "reduzir movimento".
- **Referências estudadas.** souv.tech (acabamento e movimento), primal-instinct.net (3D conduzido pela rolagem) e typewave (tipografia revelada aos poucos). Usadas como inspiração, sem copiar.
- **Design no Figma.** Variáveis de cor (claro e escuro), espaçamentos, estilos de texto, logo em 3 variações e componentes da home ficam num arquivo privado do Figma, visível só para o dono do projeto.
- **Origem.** O projeto renasce do "dash-digital", que foi arquivado como privado. Este repositório começa com histórico limpo; o código bom será portado arquivo por arquivo na Fase 1.
