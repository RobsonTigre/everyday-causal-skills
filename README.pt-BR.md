[🇺🇸  English](README.md) | 🇧🇷  **Português (BR)**

# everyday-causal-skills

<p align="center">
  <img src="assets/cover/cover.gif" alt="everyday-causal-skills" width="100%" />
</p>

## Funcionou mesmo, ou você só teve sorte?

A conversão subiu 12% na semana em que você lançou o novo checkout. Foi o checkout, o tráfego de feriado, ou seu concorrente subindo preços na mesma semana? Enquanto você não souber responder essa pergunta, você não pode dizer de verdade que sua mudança "funcionou."

Este plugin dá ao seu agente de código o workflow que eu uso: escolher o método certo para os dados que você tem, verificar as suposições antes de confiar na resposta, escrever a análise em R ou Python e testar a robustez do resultado.

É um plugin de inferência causal para agentes de IA, criado como companheiro do [Everyday Causal Inference](https://www.everydaycausal.com/).

**Funciona com:** Claude Code · Gemini CLI · GitHub Copilot CLI · Codex CLI · Cursor

**Para quem é:** qualquer pessoa que precisa tomar decisões baseadas em evidência. Marketing e growth, produto, BI, ciência de dados, revenue e ops, pesquisadores de políticas públicas e estudantes.

## O que este plugin faz por você

O plugin funciona em cinco etapas, desde refinar a pergunta que você quer responder até escrever o relatório. Você pode começar por qualquer uma.

```
→ Descreva seu problema
→ Receba uma recomendação de método
→ Verifique premissas e estruture a análise
→ Teste a robustez dos resultados
→ Escreva o relatório executivo
```

### Exemplo 1: Planejando um teste A/B

Um time de e-commerce redesenhou a página de checkout e quer saber se isso aumenta a conversão antes de liberar para todo mundo. Eles não sabem por quanto tempo o teste precisa rodar.

> **Você:** `/causal-experiments` Redesenhamos a página de checkout e queremos fazer um teste A/B para saber se aumenta a conversão. Por quanto tempo precisamos rodar o experimento?

O plugin faz algumas perguntas em linguagem simples: qual é a taxa de conversão atual, quantos visitantes vocês recebem por semana e qual é a menor melhoria que justificaria o redesign. A partir das respostas, ele calcula o tamanho de amostra necessário e diz quantas semanas o teste precisa rodar para detectar essa diferença de forma confiável.

Depois, ele sinaliza decisões de design que você talvez não tenha pensado — como se deve aleatorizar por visitante ou por sessão, e como lidar com usuários que veem as duas versões durante o teste.

> **Você:** Podemos aleatorizar por visitante usando um cookie. E os usuários que abandonam e voltam depois?

Ele te guia por esses casos, escreve o código de análise em R ou Python e inclui as verificações necessárias: diagnósticos de balanceamento para garantir que os grupos são comparáveis e um plano de análise pré-registrado para evitar que você garimpe resultados depois.

Quando o teste é lançado, a análise já está pronta. Quando os dados chegam, você roda o código e tem a resposta.

### Exemplo 2: Medindo o impacto de um programa de fidelidade

Uma empresa de varejo lançou um programa de fidelidade em 12 das suas 50 lojas e quer saber se as compras recorrentes realmente aumentaram — ou se as lojas que receberam o programa já estavam em tendência de alta.

> **Você:** `/causal-planner` Lançamos um programa de fidelidade em 12 lojas há três meses. As outras 38 ainda não receberam. Quero saber se as compras recorrentes aumentaram por causa do programa.

O plugin pergunta sobre a estrutura dos dados — há quanto tempo os registros existem, se você escolheu as 12 lojas ou se elas foram designadas de alguma outra forma, e qual resultado você está acompanhando. Com base nas respostas, recomenda diferenças em diferenças e explica por quê: você tem grupos de tratamento e controle com dados antes e depois do lançamento.

> **Você:** `/causal-did` Tenho taxas semanais de compra recorrente para todas as 50 lojas nos últimos 18 meses.

A skill verifica se as lojas tratadas e não tratadas seguiam tendências semelhantes antes do programa ser lançado — a premissa-chave que sustenta o método. Ela escreve o código de estimação em R ou Python, roda testes placebo e de robustez e sinaliza problemas antes de você perder tempo com resultados que não se sustentam.

Com a estimativa em mãos, `/causal-auditor` submete a análise a um stress-test: algo além do programa poderia explicar a diferença? As 12 lojas foram escolhidas de um jeito que enviesaria o resultado? Você recebe uma lista de ameaças para endereçar antes de apresentar os achados.

## Skills

<p align="center">
  <img src="assets/flowchart.png" alt="fluxo de trabalho do everyday-causal-skills" width="100%" />
</p>

| Skill | Finalidade |
|---|---|
| `/causal-planner` | Descreva uma questão causal em linguagem natural e receba uma recomendação de método com plano de análise |
| `/causal-dag` | Mapeia relações causais, encontra conjuntos de ajuste, detecta controles ruins |
| `/causal-experiments` | Desenhe e analise RCTs e testes A/B (análise de poder, verificação de aleatorização, diagnóstico de balanceamento) |
| `/causal-did` | Diferenças em diferenças com suporte para adoção escalonada, TWFE e estudos de evento |
| `/causal-iv` | Estimação por variáveis instrumentais com 2SLS, diagnóstico de instrumentos fracos e verificação de exclusão |
| `/causal-rdd` | Regressão descontínua sharp e fuzzy com seleção de bandwidth e testes de manipulação |
| `/causal-sc` | Controle sintético com ponderação de doadores, diagnóstico de ajuste pré-tratamento e testes placebo |
| `/causal-matching` | Matching por escore de propensão, IPW e estimadores duplamente robustos com diagnóstico de balanceamento |
| `/causal-hte` | Efeitos heterogêneos de tratamento com Causal Forest, DML e aprendizado de políticas (policytree) |
| `/causal-timeseries` | Séries temporais interrompidas e CausalImpact com validação em dados reservados e interrupção da análise se o placebo pré-tratamento falhar |
| `/causal-auditor` | Stress-test de qualquer análise finalizada contra cinco categorias de ameaças à validade |
| `/causal-roi` | Traduza um efeito causal estimado em dinheiro — ROI incremental, breakeven, cascata de projeção e um veredito de lançar/escalonar/dimensionar/matar |
| `/causal-report` | Compile sua análise em um relatório estruturado — modo business, acadêmico ou híbrido — com tabelas, figuras e resumos de métodos |
| `/causal-exercises` | Pratique com dados simulados com ground truth conhecido e receba feedback sobre sua abordagem |

> **Uma nota sobre `/causal-dag`:** Esta skill é fundamentalmente diferente das demais. Uma skill como `/causal-did` recebe um estimando bem definido e gera código de estimação correto — "correto" é claro. `/causal-dag` recebe o seu conhecimento de domínio e ajuda a estruturá-lo em um grafo formal — "correto" é muito mais difícil de definir. Um DAG codifica *premissas*, não fatos. Cada seta que você inclui e cada seta que você omite é uma afirmação que você precisa estar preparado para defender. A IA pode ajudar a organizar e formalizar seu raciocínio, mas não pode fornecer o conhecimento de domínio que torna um DAG crível. Não trate o output como validação do seu modelo causal.

### Como funciona a tradução de ROI

`/causal-roi` transforma uma estimativa de efeito em uma decisão: quanto o efeito vale em dinheiro, quanto custa, onde fica o breakeven e se os números dizem lançar, escalonar o rollout, dimensionar a aposta ou matar o projeto.

Quatro coisas para saber:

1. **Exige uma estimativa de efeito.** Vinda dos artefatos salvos por uma skill de método, ou fornecida diretamente na conversa. A skill nunca estima o efeito por conta própria, e não dispara para ROI contábil comum, retorno de ações ou contas de imóveis.
2. **Começa com um portão de normalização.** Antes de qualquer conta de dinheiro, ela estabelece o que a sua estimativa mede — lucro ou receita, por qual unidade, em qual período, quais custos já estão embutidos — e qual população o estimando realmente cobre (um efeito por complier nunca é multiplicado pela sua base inteira de usuários).
3. **Nunca inventa parâmetros financeiros.** Taxas de decaimento, taxas de desconto, curvas de adoção, margens, custos: vêm dos seus dados ou do seu time de finanças, rodam como uma faixa de sensibilidade rotulada que você aprova, ou o veredito é retido. Tudo é calculado por um script R/Python gerado que você pode inspecionar e reexecutar — nunca aritmética conversacional.
4. **O resultado é um one-pager** (`roi.md` mais um `roi-results.csv` legível por máquina): uma cascata de projeção do número ingênuo ao número honesto, ROI como faixa, breakeven derivado do mesmo pipeline, o veredito e as premissas em que tudo isso se apoia.

### Como funciona o relatório

`/causal-report` é a etapa final do workflow. Ele lê os artefatos salvos pelas outras skills — plano, notas de implementação, achados da auditoria, tradução de ROI e código de análise — e compila tudo em um relatório estruturado.

Três coisas para saber:

1. **Funciona melhor após o workflow completo** (planner → método → auditor → roi), mas não exige isso. Se você fez sua análise fora do plugin ou usou apenas algumas skills, a skill de relatório faz uma entrevista para preencher as lacunas. Valores monetários vêm do `/causal-roi` ou de números que você fornece — o relatório nunca deriva ROI por conta própria.
2. **Cria a pasta do projeto se não existir.** Você não precisa ter rodado `/causal-planner` antes.
3. **Três modos.** Business (linguagem simples, acionável), Acadêmico (notação formal, tabelas completas) ou Híbrido (acessível com rigor metodológico). Você escolhe quando o relatório começa.

Figuras são geradas a partir do seu código de análise. A skill tenta rodar o código de plotagem no seu ambiente R ou Python. Se um pacote estiver faltando ou o código falhar, ela inclui o código no relatório como fallback e oferece ajuda para configurar seu ambiente.

## Como funciona

Cada skill de método segue cinco etapas: setup, premissas, implementação, robustez e interpretação.

Salvaguardas em cada etapa:

- **Verification gate.** O plugin não interpreta resultados até ter visto o output real do seu código, não apenas o código em si.
- **Severity flags.** Problemas fatais (como premissas violadas) bloqueiam o progresso; problemas sérios são sinalizados como ressalvas; atalhos de racionalização são apontados.
- **Method integration.** Cada skill sabe o que vem antes, o que vem depois e o que sugerir quando as premissas falham.

## Instalação

Escolha sua plataforma abaixo e clique para expandir as instruções.

<details>
<summary><h3>Claude Code</h3></summary>

Execute estes comandos no prompt do Claude Code:

```bash
# 1. Registrar o marketplace
/plugin marketplace add RobsonTigre/everyday-causal-skills

# 2. Instalar o plugin (formato: plugin@marketplace)
/plugin install everyday-causal-skills@everyday-causal-skills

# 3. Ativar
/reload-plugins
```

Para atualizar:

```bash
/plugin marketplace update everyday-causal-skills
/plugin update everyday-causal-skills@everyday-causal-skills
/reload-plugins
```

Para atualizar automaticamente ao iniciar: `/plugin` → aba **Marketplaces** → ative **auto-update**.

</details>

<details>
<summary><h3>Gemini CLI</h3></summary>

Execute no terminal (fora de uma sessão interativa do Gemini):

```bash
gemini extensions install https://github.com/RobsonTigre/everyday-causal-skills
```

Quando solicitado, confirme a revisão de segurança.

Para verificar: `gemini extensions list`

Para atualizar:

```bash
gemini extensions update everyday-causal-skills
```

</details>

<details>
<summary><h3>GitHub Copilot CLI</h3></summary>

```bash
copilot plugin install RobsonTigre/everyday-causal-skills
```

Para verificar: `copilot plugin list`

Para atualizar: `copilot plugin update everyday-causal-skills`

</details>

<details>
<summary><h3>Codex CLI</h3></summary>

```bash
git clone https://github.com/RobsonTigre/everyday-causal-skills.git
cp -r everyday-causal-skills/skills/* ~/.agents/skills/
```

Depois reinicie o Codex.

Para atualizar, baixe a versão mais recente do clone feito acima e copie novamente, depois reinicie o Codex:

```bash
cd everyday-causal-skills && git pull
cp -r skills/* ~/.agents/skills/
```

</details>

<details>
<summary><h3>Cursor</h3></summary>

```bash
mkdir -p ~/.cursor/plugins/local
git clone https://github.com/RobsonTigre/everyday-causal-skills.git ~/.cursor/plugins/local/everyday-causal-skills
```

Depois reinicie o Cursor.

Para atualizar, baixe a versão mais recente e reinicie o Cursor:

```bash
cd ~/.cursor/plugins/local/everyday-causal-skills && git pull
```

</details>

<details>
<summary><h3>Instalação manual</h3></summary>

Se seu agente suporta o padrão SKILL.md mas não está listado acima, clone o repositório e aponte seu agente para o diretório `skills/`:

```bash
git clone https://github.com/RobsonTigre/everyday-causal-skills.git
```

Cada skill fica em `skills/<nome-da-skill>/SKILL.md`.

</details>

---

Verifique com `/causal-planner`. Se perguntar sobre seu problema causal, está tudo pronto.

## Recursos

Este plugin ajuda você a pensar em problemas causais passo a passo, mas não substitui o seu julgamento. IAs podem cometer erros, especialmente ao interpretar premissas específicas do contexto. Para o raciocínio por trás de cada método, consulte o livro.

- [Everyday Causal Inference: How to Estimate, Test, and Explain Impacts with R and Python](https://www.everydaycausal.com/), por [Robson Tigre](https://www.robsontigre.com/)

### Recomendados para usuários do Claude Code

- [superpowers](https://github.com/obra/superpowers): ajuda a IA a pensar antes de agir, planejando e raciocinando sobre problemas em vez de pular direto para código ou respostas
- [claude-mem](https://github.com/thedotmack/claude-mem): captura informações relevantes entre sessões e as recupera quando necessário, dando à IA uma memória de trabalho

## Roadmap

- [ ] **Estimadores de causal ML**: incorporar métodos de causal ML nas skills de métodos existentes
- [ ] **`/causal-sensitivity`**: E-values, limites de Rosenbaum, viés de variável omitida (Cinelli & Hazlett)
- [ ] **`/causal-mediation`**: efeitos diretos/indiretos, mediação natural e controlada
- [ ] **`/causal-news`**: resumos de artigos recentes de inferência causal
- [ ] **Fundamentar skills em referências seminais**: vincular cada skill às suas referências seminais com resultados-chave e premissas
- [ ] **Otimização de tokens**: comprimir arquivos SKILL.md para reduzir custo de tokens sem perder precisão

## Preparação das avaliações de qualidade

As avaliações de lançamento usam o Codex CLI conectado à sua assinatura do ChatGPT
para gerar e avaliar respostas. Esse fluxo não exige assinatura do Claude nem chave de API.
Execute `codex login status` e siga a [configuração das avaliações](evals/README.md#what-a-measurement-needs).
Aplicam-se os limites de uso do Codex no ChatGPT; o lançamento usa o modelo e o nível
de raciocínio definidos em `evals/config.release.yaml`.

Antes de aprovar uma avaliação de qualidade com chamadas a modelos, execute `python evals/feasibility_report.py`
para gerar um relatório consultivo offline dos 37 casos da Camada 4. O comando não faz chamadas
a modelos nem altera decisões de avaliação ou lançamento. Veja as [instruções do relatório](evals/README.md#offline-advisory-feasibility-report).

O relatório também compara pausas explícitas da conversa com a cobrança de uma
resposta final, considerando respostas já fornecidas e modos diretos ou alternativos
suportados. Relações incertas ficam como notas para revisão; o relatório não certifica viabilidade.
