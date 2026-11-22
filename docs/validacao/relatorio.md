# Relatório de validação · v1

> Data: 22/11/2026 · Endereço testado: https://validacao.manguestack.pages.dev (prévia protegida) e o build local servido pelo Cloudflare Pages

## Quem validou

A rodada com 3 pessoas de fora prevista no [roteiro](roteiro.md) foi trocada por uma validação feita pelo próprio autor, que é desenvolvedor e faz parte do público do site. O roteiro, as tarefas e os critérios continuaram os mesmos. A rodada com outras pessoas pode ser feita depois do lançamento, com o site já aberto.

## Tarefas

Feitas no celular (375 × 812), sem login, partindo da home.

| # | Tarefa | Concluiu? | Ações | Observação |
|---|---|---|---|---|
| 1 | Encontrar 3 empresas de saúde que usam inteligência artificial | sim | 3 | Filtros de área e tecnologia: 23 empresas |
| 2 | Abrir a página de vagas de uma empresa que está contratando | sim | 3 | Botão "Ver vagas" no perfil |
| 3 | Chegar ao site oficial ou ao LinkedIn de uma empresa desconhecida | sim | 2 | Links no topo do perfil |
| 4 | Explicar por que uma empresa tem dados parciais | sim | 2 | O bloco "O que ainda falta" explica cada pendência |

Todas as tarefas foram concluídas em até 4 ações.

## Verificações técnicas

| Verificação | Resultado |
|---|---|
| Acessibilidade (axe), tema claro e escuro, todas as páginas | Nenhum problema, depois de clarear o fundo de três etiquetas que davam contraste de 4,3:1 a 4,4:1 |
| Varredura de dados pessoais no site publicado (CPF, CNPJ, e-mail, perfil pessoal do LinkedIn) | Nenhum encontrado |
| Nomes de pessoas nas descrições | 4 descrições citavam fundadores ou dirigentes pelo nome. Corrigido no pipeline (abaixo) |
| Páginas de vagas da curadoria | 28 de 28 respondem |
| Cabeçalhos de segurança (CSP, X-Frame-Options, cache) | Conferidos no build servido pelo Cloudflare |
| Pipeline | 149 testes, ruff e mypy estrito sem erros |
| Site | 74 testes, lint, tipos e build sem erros |

## Nomes de pessoas nas descrições

O diretório do Porto Digital traz descrições escritas pelas próprias empresas. Quatro delas contavam a história da empresa citando pessoas pelo nome: fundadores, sócios, presidente. Isso não é dado sensível, mas quebra o princípio "empresas, nunca pessoas" e a promessa da página `/dados`.

Correção: o pipeline agora remove da descrição cada frase que cita uma pessoa e avisa no resumo da coleta quantas descrições foram encurtadas. Uma frase é removida quando tem:

- um primeiro nome brasileiro comum seguido de sobrenome (exceto "São", "Santo" e "Santa", que indicam lugares); ou
- um cargo (sócio, fundador, presidente, CEO, diretor, professor, líder) seguido de nome e sobrenome.

Os testes garantem que frases como "expertise dos fundadores", "líder no mercado da América Latina" e "Criado por profissionais da ponta" continuam no texto. Nos dados atuais, a regra encontra exatamente as 4 descrições e nenhuma outra.

## Critérios de aprovação

- Cada tarefa concluída sem ajuda: **sim**
- Nenhum problema impediu o uso no celular: **sim**
- Nenhum dado pessoal no site: **sim**, depois da correção dos nomes

**A v1 está aprovada para lançamento.**
