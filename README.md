# MangueStack

**Todo o ecossistema de tecnologia do Recife, num só lugar.**

A MangueStack reúne as empresas de tecnologia da cidade e os dados abertos sobre elas num hub gratuito, para quem quer **conhecer, aprender, descobrir e se conectar**: quem está chegando no setor, quem já trabalha nele, recrutadores, estudantes e universidades.

Feito no Recife, para o Recife. Projeto independente: usa dados públicos e oficiais, mas não fala em nome do Porto Digital nem da Prefeitura do Recife.

## Status

| Fase | O que entrega | Situação |
|---|---|---|
| **0 · Propósito e identidade** | Propósito, público, princípios, nome, identidade visual e sistema de movimento | Concluída |
| 1 · Conhecer e conectar | Pipeline de dados sem dados pessoais, diretório pesquisável de empresas, página oficial e LinkedIn das empresas | Próxima |
| 2 · Descobrir | Vagas abertas a partir das páginas de carreira das empresas | Planejada |
| 3 · Aprender | Painel do mercado: crescimento do setor, áreas e bairros | Planejada |

Cada fase começa com uma proposta em [`docs/propostas/`](docs/propostas/), revisada antes de qualquer código, seguindo o ciclo **inovar → planejar → melhorar → consolidar**.

## Princípios

1. **Empresas, nunca pessoas.** Nada de CPF, nome de pessoa física, endereço residencial ou perfil pessoal. A minimização acontece na fonte: só se busca o que será exibido.
2. **Todo dado tem fonte.** Cada número mostra de onde veio e quando foi atualizado. Estimativa é chamada de estimativa.
3. **Custo zero para operar e para usar.** Site estático no Cloudflare Pages, atualização automática pelo GitHub Actions.
4. **Nenhum dado no git.** O repositório guarda código e documentação. Os dados são gerados e publicados pelo pipeline.
5. **Independência.** Nome e identidade próprios, sem sugerir vínculo oficial.

## O que há aqui

| Caminho | Conteúdo |
|---|---|
| [`docs/propostas/000-fase-0-proposito.md`](docs/propostas/000-fase-0-proposito.md) | Proposta e decisões da Fase 0 |
| [`prototipos/manguestack-movimento.html`](prototipos/manguestack-movimento.html) | Protótipo da home com o sistema de movimento "a ponte se constrói" |
| [`prototipos/estudo-logo.html`](prototipos/estudo-logo.html) | Estudo isolado das três transições do logo |
| [`assets/creditos.json`](assets/creditos.json) | Autores, licenças e regras de uso das fotos |

Os protótipos usam GSAP, ScrollTrigger e Lenis, carregados de CDN. Para abrir localmente, sirva a pasta `prototipos/` com qualquer servidor estático, por exemplo:

```bash
python -m http.server 5173 --directory prototipos
```

## Identidade

- **Símbolo:** a ponte sobre a maré, com a linha dourada do sol no Capibaribe.
- **Cores:** inspiradas no casario do Recife Antigo (areia, verde-mangue, azul-maré, terracota e ocre), com tema claro e escuro.
- **Tipografia:** Bricolage Grotesque nos títulos e Inter nos textos.
- **Movimento:** o logo é a única assinatura. A abertura constrói o símbolo, e cada peça dele (quadrado, arco e maré) revela uma foto real do Recife.

## Créditos e licenças

O código e a documentação estão sob a [licença MIT](LICENSE).

As fotos em `prototipos/img/` **não** estão sob a licença MIT. Elas vêm do Wikimedia Commons, cada uma com a licença do seu autor (CC0 ou CC BY), listadas em [`assets/creditos.json`](assets/creditos.json) e indicadas junto de cada imagem no site.

Dados: [Portal de Dados Abertos do Recife](https://dados.recife.pe.gov.br).
