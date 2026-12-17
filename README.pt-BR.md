[🇺🇸  English](README.md) | 🇧🇷  **Português (BR)**

# everyday-causal-skills

<p align="center">
  <img src="assets/cover/cover.gif" alt="everyday-causal-skills" width="100%" />
</p>

Se você conhece o problema de negócio, mas precisa de orientação sobre como investigá-lo, o plugin ajuda você a planejar e conduzir uma análise causal confiável.

Se você já sabe qual método usar, o plugin ajuda você a fazer a análise em R ou Python, conferir os resultados e explicar o que eles significam.

Suponha que a taxa de conversão tenha subido 12% na semana em que você lançou um novo checkout. Só esse aumento não permite afirmar que o novo checkout "funcionou." Mesmo com o checkout anterior, a conversão poderia ter subido por causa do tráfego no feriado ou porque um concorrente aumentou os preços.

Este plugin de inferência causal complementa o livro [Everyday Causal Inference](https://www.everydaycausal.com/). Com ele, seu agente de IA pode seguir o mesmo processo que eu uso para escolher um método adequado aos dados, verificar as premissas, escrever o código da análise e testar a robustez do resultado.

**Funciona com:** Claude Code · Gemini CLI · GitHub Copilot CLI · Codex CLI · Cursor

[Instruções de instalação](#instalação)

## Como o plugin funciona

Você pode começar por qualquer etapa e usar cada skill separadamente. Se já estimou o efeito do novo checkout sobre a taxa de conversão, por exemplo, pode ir direto à etapa 4 e passar essa estimativa para `/causal-roi`.

1. **Planeje a análise.** Defina o efeito que você quer medir e veja que comparação os dados permitem fazer.
2. **Escolha e aplique o método.** O plugin ajuda a escolher um método adequado aos dados, explica em que condições ele funciona e escreve o código em R ou Python.
3. **Avalie os resultados.** Investigue o que mais poderia explicar o resultado e verifique se outras formas de analisar os dados levam à mesma conclusão.
4. **Estime o impacto financeiro, se for relevante.** Use o efeito estimado para avaliar se os benefícios compensam os custos e calcular o retorno sobre o investimento (ROI).
5. **Comunique os resultados.** Prepare um relatório que explique o que você descobriu, quais são as limitações da análise e como elas afetam a decisão.

## Exemplos

### O programa de fidelidade aumentou as compras recorrentes?

Sua empresa lançou um programa de fidelidade em 12 das 50 lojas da rede. Se as compras recorrentes já vinham crescendo nessas lojas, como saber se o programa fez diferença? Você começa pedindo ajuda ao plugin para escolher o método.

> **Você:** `/causal-planner` Lançamos um programa de fidelidade em 12 lojas há três meses. As outras 38 ainda não receberam. Quero saber se as compras recorrentes aumentaram por causa do programa.

O plugin pergunta desde quando há registros, como as 12 lojas foram escolhidas e qual indicador você acompanha. Com base nas respostas, recomenda o método de diferenças em diferenças. Como há dados de antes e depois do lançamento, você pode comparar a variação nas compras recorrentes nas 12 lojas com a variação nas outras 38.

> **Você:** `/causal-did` Tenho taxas semanais de compra recorrente para todas as 50 lojas nos últimos 18 meses.

A skill verifica se as lojas tratadas e não tratadas seguiam tendências semelhantes antes do programa ser lançado — a premissa-chave que sustenta o método. Ela escreve o código em R ou Python para estimar o efeito, faz testes placebo e de robustez e aponta problemas que podem comprometer a estimativa.

Depois que você estima o efeito, `/causal-auditor` pergunta o que mais poderia explicar a diferença. Por exemplo, a forma como as 12 lojas foram escolhidas pode ter distorcido o resultado? Você recebe uma lista de possíveis problemas para investigar antes de apresentar os resultados.

### Quanto tempo deve durar o teste A/B no checkout?

Desta vez, você já escolheu o método. Sua equipe quer testar uma nova versão da página de finalização da compra (checkout) antes de disponibilizá-la para todos. Por isso, você pode ir direto ao planejamento do teste.

> **Você:** `/causal-experiments` Redesenhamos a página de checkout e queremos fazer um teste A/B para saber se aumenta a conversão. Por quanto tempo precisamos rodar o experimento?

O plugin pergunta qual é a taxa de conversão atual, quantos visitantes o site recebe por semana e qual é o menor aumento na conversão que justificaria a mudança. Com essas informações, calcula o tamanho da amostra e indica quantas semanas o teste precisa durar para detectar essa diferença de forma confiável.

O plugin também levanta duas questões sobre o teste. O sorteio da versão do checkout deve ser feito por visitante ou por sessão? Como lidar com quem vê as duas versões durante o teste?

> **Você:** Podemos aleatorizar por visitante usando um cookie. E os usuários que abandonam e voltam depois?

Ele te guia por esses casos, escreve o código de análise em R ou Python e inclui as verificações necessárias: diagnósticos de balanceamento para garantir que os grupos são comparáveis e um plano de análise pré-registrado para evitar que você garimpe resultados depois.

Quando o teste é lançado, a análise já está pronta. Quando os dados chegam, você roda o código e tem a resposta.

## Instalação

Selecione sua plataforma para ver as instruções. Se ela não estiver na lista, consulte **Instalação manual**.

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

Para atualizar o plugin, execute os dois comandos abaixo. O primeiro baixa as alterações do repositório e o segundo copia as skills para a pasta usada pelo Codex. Em seguida, reinicie o Codex.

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

Execute o comando abaixo para atualizar o plugin. Quando ele terminar, reinicie o Cursor.

```bash
cd ~/.cursor/plugins/local/everyday-causal-skills && git pull
```

</details>

<details>
<summary><h3>Instalação manual</h3></summary>

Se o seu agente não estiver na lista e for compatível com o padrão SKILL.md, clone o repositório. Depois, configure o agente para usar a pasta `skills/`.

```bash
git clone https://github.com/RobsonTigre/everyday-causal-skills.git
```

Cada skill fica em `skills/<nome-da-skill>/SKILL.md`.

</details>

---

Execute `/causal-planner` no seu agente. Se ele perguntar qual questão causal você quer investigar, a instalação funcionou.

## Skills

<p align="center">
  <img src="assets/flowchart.png" alt="fluxo de trabalho do everyday-causal-skills" width="100%" />
</p>

| Skill | Finalidade |
|---|---|
| `/causal-planner` | Descreva sua questão causal com suas próprias palavras e receba uma recomendação de método e um plano de análise |
| `/causal-dag` | Mapeie as relações causais, identifique conjuntos de variáveis para ajuste e veja quais variáveis você deve evitar controlar |
| `/causal-experiments` | Planeje e analise experimentos controlados aleatorizados (RCTs) e testes A/B. Avalie o poder estatístico, a aleatorização e o balanceamento dos grupos |
| `/causal-did` | Estime efeitos por diferenças em diferenças. A skill contempla adoção escalonada, efeitos fixos de unidade e tempo (TWFE) e estudos de evento |
| `/causal-iv` | Estime efeitos com variáveis instrumentais por mínimos quadrados em dois estágios (2SLS), verifique se os instrumentos são fracos e avalie a restrição de exclusão |
| `/causal-rdd` | Aplique regressão descontínua sharp ou fuzzy, escolha a largura da janela (bandwidth) e teste se houve manipulação no ponto de corte |
| `/causal-sc` | Construa um controle sintético, atribua pesos às unidades doadoras, avalie o ajuste antes do tratamento e faça testes placebo |
| `/causal-matching` | Use pareamento (matching) por escore de propensão, ponderação pelo inverso da probabilidade (IPW) ou estimadores duplamente robustos e verifique o equilíbrio das covariáveis |
| `/causal-hte` | Use Causal Forest e double machine learning (DML) para estimar como o efeito do tratamento varia. Use o policytree para definir regras de tratamento (aprendizado de políticas) |
| `/causal-timeseries` | Analise séries temporais interrompidas e use o CausalImpact. A skill verifica o ajuste com dados reservados para validação e interrompe a análise se o teste placebo pré-tratamento falhar |
| `/causal-auditor` | Investigue cinco tipos de problema que podem comprometer a validade de uma análise já concluída |
| `/causal-roi` | Calcule o ROI incremental e o ponto de equilíbrio a partir do efeito causal estimado. Veja cada ajuste na projeção e se a skill recomenda prosseguir com o projeto e em que escala |
| `/causal-report` | Organize a análise em um relatório estruturado no modo Business, Acadêmico ou Híbrido, com tabelas, figuras e resumos dos métodos |
| `/causal-exercises` | Pratique com dados simulados em que o efeito é conhecido e receba comentários sobre a sua análise |

<details>
<summary>Cabe a você justificar cada seta que inclui no diagrama causal (DAG) e cada seta que deixa de fora.</summary>

O diagrama que você constrói com `/causal-dag` representa suas *premissas* sobre as relações causais. Desenhar o diagrama não comprova essas relações nem valida seu modelo causal.

Uma skill como `/causal-did` recebe um estimando bem definido (o efeito que você quer estimar) e gera o código correto para estimá-lo. Nesse caso, é claro o que significa "correto". Com `/causal-dag`, definir o que é "correto" é muito mais difícil. A IA ajuda a organizar o que você sabe em um grafo formal, mas não substitui o conhecimento do assunto que dá credibilidade ao grafo.

</details>

<a name="como-funciona-a-tradução-de-roi"></a>
<details>
<summary>Como usar a estimativa do efeito para decidir se vale a pena investir?</summary>

`/causal-roi` compara o valor financeiro do efeito estimado com o custo do investimento e calcula o ponto de equilíbrio. A skill pode recomendar que você lance o projeto para todos, faça o lançamento por etapas, limite o alcance do projeto ou encerre a iniciativa.

1. **Comece com uma estimativa do efeito.** A skill lê a estimativa salva por uma skill de método ou usa a que você informa na conversa. Ela nunca estima o efeito por conta própria. Cálculos de ROI contábil convencional, retorno de ações ou investimentos imobiliários não acionam a skill.
2. **Confira o que a estimativa mede.** Antes de calcular o impacto financeiro, a skill verifica se você estimou o efeito sobre o lucro ou a receita, em que unidade e em qual período. Também verifica quais custos já estão incluídos e a quem a estimativa se aplica. Por exemplo, se o efeito se aplica apenas ao grupo dos compliers, a skill nunca o multiplica pelo número total de usuários.
3. **Informe os dados financeiros.** A skill nunca inventa valores para as taxas de decaimento e de desconto, a adesão ao longo do tempo, as margens ou os custos. Esses valores vêm dos seus dados ou da equipe financeira. Para os valores que faltam, você pode aprovar um intervalo claramente identificado para a análise de sensibilidade. Se algum valor não tiver uma fonte nem um intervalo aprovado, a skill não faz uma recomendação. Tudo é calculado por um script R/Python gerado que você pode inspecionar e reexecutar — nunca aritmética conversacional.
4. **Avalie a recomendação.** Você recebe um resumo de uma página (`roi.md`) e um arquivo para leitura automatizada (`roi-results.csv`). O resumo mostra cada ajuste da projeção inicial até o valor final, o intervalo do ROI, o ponto de equilíbrio obtido pelo mesmo cálculo, a recomendação e as premissas em que ela se baseia.

</details>

<a name="como-funciona-o-relatório"></a>
<details>
<summary>De que você precisa para preparar o relatório?</summary>

Na última etapa, `/causal-report` prepara um relatório estruturado com os arquivos que as outras skills salvaram. O relatório reúne o plano, as notas de implementação, os resultados da auditoria, o impacto financeiro e o código da análise.

1. **Você não precisa usar todas as skills.** A skill funciona melhor depois de todas as etapas (planner → método → auditor → roi). Se você fez a análise fora do plugin ou usou apenas algumas skills, o plugin pede as informações que faltam para completar o relatório. A skill nunca calcula o ROI por conta própria. Os valores monetários vêm de `/causal-roi` ou são informados por você.
2. **Você pode começar sem uma pasta do projeto.** A skill cria a pasta se ela ainda não existir. Você não precisa executar `/causal-planner` antes.
3. **Escolha um dos três modos ao iniciar o relatório.** O modo Business usa linguagem simples e orienta a decisão. O Acadêmico usa notação formal e inclui as tabelas completas. O Híbrido combina linguagem acessível com rigor metodológico.

Para gerar as figuras, a skill tenta executar o código dos gráficos da sua análise no seu ambiente R ou Python. Se faltar algum pacote ou se o código falhar, a skill inclui o código no relatório e oferece ajuda para configurar o ambiente.

</details>

<a name="como-funciona"></a>

## O que o plugin verifica e o que cabe a você avaliar

O fluxo apresentado no início deste guia vai do planejamento da análise à apresentação dos resultados. Cada skill que aplica um método tem cinco etapas próprias. Você prepara a análise, examina as premissas, aplica o método, testa a robustez dos resultados e os interpreta.

O plugin faz verificações em cada etapa.

- **Basta mostrar o código?** Não. Para interpretar os resultados, o plugin precisa ver o que o código produziu ao ser executado.
- **A análise pode continuar?** Problemas fatais (como premissas violadas) bloqueiam o progresso. O plugin apresenta os problemas sérios como ressalvas. Também questiona justificativas frágeis para ignorar um problema ou deixar de fazer uma verificação.
- **E se uma premissa não se sustentar?** Cada skill leva em conta as etapas anteriores e seguintes do fluxo e sugere como prosseguir.

**Cabe a você avaliar se as premissas fazem sentido no seu caso.** O plugin ajuda nessa avaliação, mas a IA pode se enganar ao interpretar as particularidades do seu problema.

## Recursos

Para entender o raciocínio por trás de cada método, consulte o livro.

- [Everyday Causal Inference: How to Estimate, Test, and Explain Impacts with R and Python](https://www.everydaycausal.com/), por [Robson Tigre](https://www.robsontigre.com/)
- [Avaliações (evals)](evals/) — Casos de teste e instruções para verificar a qualidade das respostas da IA.

## Roadmap

O plano inclui três novas skills e melhorias nas atuais.

- [ ] Incluir **estimadores de aprendizado de máquina causal (causal ML)** nas skills que já aplicam métodos de inferência causal.
- [ ] Criar **`/causal-sensitivity`** para avaliar se um fator não observado poderia mudar a conclusão da análise. Incluir E-values, limites de Rosenbaum e a análise de viés por variável omitida de Cinelli & Hazlett.
- [ ] Criar **`/causal-mediation`** para investigar quanto do efeito passa por uma variável intermediária. Incluir efeitos diretos e indiretos, além de análises de mediação natural e controlada.
- [ ] Criar **`/causal-news`** para resumir artigos recentes sobre inferência causal.
- [ ] Incluir em cada skill links para os **estudos que a fundamentam** e destacar seus principais resultados e premissas.
- [ ] **Reduzir o custo com tokens** encurtando as instruções dos arquivos SKILL.md sem perder precisão.
