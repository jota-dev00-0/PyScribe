# Documentador Automático de Repositório Specification

**Approved**: 2026-11-24 - user: "Aprovar tudo e executar inline (Recomendado)"

## Problem Statement

Repositórios pequenos acumulam funções, classes e READMEs sem documentação porque escrever docstrings é repetitivo e fácil de esquecer. Um agente com acesso limitado ao repositório pode propor essa documentação, mas precisa de barreiras rígidas para nunca alterar lógica, nunca gravar sem confirmação e nunca ler arquivos desnecessários.

## Goals

- [ ] Listar alvos sem documentar com `ast`, sem chamar o LLM para descobrir o que falta.
- [ ] Gerar docstrings Google style e seções de README com o modelo Groq gratuito.
- [ ] Impedir, no código, qualquer alteração de lógica, caminho fora da raiz ou gravação sem `--apply`.
- [ ] Registrar cada chamada de ferramenta em JSONL para auditar as decisões do agente.

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
| ------- | ------ |
| Documentar linguagens além de Python e README Markdown | O pedido cobre `.py` e READMEs apenas |
| Documentar arquivos em `docs/` que não sejam README | Usuário limitou o escopo Markdown a "Todos os READMEs" |
| Modelo pago ou fallback automático entre modelos | Usuário escolheu alternativa gratuita; `gpt-oss-20b` atende |
| Enviar código para serviços próprios além da Groq | O agente usa apenas a API Groq |
| Alterar assinaturas, imports ou corpo de funções | Guardrail AD-003 proíbe mudança de AST |
| `git push`, deploy ou mudanças remotas | Fora da autorização local desta feature |

---

## Assumptions & Open Questions

Every ambiguity is resolved or recorded here - nothing is left silently unclear.

| Assumption / decision | Chosen default | Rationale | Confirmed? |
| --------------------- | -------------- | --------- | ---------- |
| Modelo Groq | `openai/gpt-oss-20b` via `GROQ_MODEL` | Llama 3.x foi descontinuado no plano gratuito em 16/08/2026; usuário delegou "qualquer alternativa gratuita boa" | y - usuário delegou |
| Falha de validação da docstring | Um retry com o mesmo modelo, depois pula o arquivo | Usuário escolheu "Pular e continuar (Recomendado)"; retry único evita gasto com fallback pago | y |
| Estilo de docstring | Google style com resumo de uma linha e seções `Args`, `Returns`, `Raises` quando aplicáveis | Usuário escolheu "Google style (Recomendado)" | y |
| Formato de log | `logs/<timestamp>.jsonl`, um registro por tool call e um registro final | Usuário escolheu "JSONL por execução (Recomendado)" | y |
| Diretório alvo | `--repo <caminho>`, padrão `.` | Configuração de runtime; não há repositório de teste criado ainda | y - padrão de CLI |
| Arquivos ignorados na varredura | `.git/`, `.venv/`, `venv/`, `node_modules/`, `logs/` | Diretórios de terceiros e de execução não são código do repositório alvo | y - padrão de segurança |
| Arquivos de teste como alvo | Sim, funções em `tests/` recebem docstrings | Usuário escolheu "Todas sem docstring" | y |
| Inicialização do git local | Necessária antes do Execute para commits atômicos | O diretório do projeto ainda não é repositório git | y - pré-requisito técnico |
| README ausente em subpasta | Criado na raiz e em toda subpasta que tenha ao menos um arquivo `.py`; pastas sem código e `docs/` ficam de fora | Usuário escolheu "Pastas com código e a raiz (Recomendado)" em 2026-11-24 | y |

**Open questions:** none - all resolved or logged above.

---

## User Stories

### P1: Guardrails que impedem dano ao repositório ⭐ MVP

**User Story**: Como mantenedor, quero que a ferramenta rejeite qualquer mudança que não seja documentação, para poder executá-la sem medo de perder lógica.

**Why P1**: É a base de segurança de todo o projeto; a ordem de construção do pedido começa por aqui.

**Acceptance Criteria**:

1. WHEN `escrever_arquivo` receives a path THEN the system SHALL resolve it and reject any path outside the target root with `CaminhoForaDaRaiz`. <!-- event-driven -->
2. IF the target path is a symlink whose resolved destination is outside the target root THEN the system SHALL reject the write with `CaminhoForaDaRaiz`. <!-- unwanted-behavior -->
3. The system SHALL reject writes to `.env`, `.git/`, virtual environment directories and `node_modules/`. <!-- ubiquitous -->
4. WHEN a `.py` content is proposed THEN the system SHALL compare the original and proposed ASTs after replacing every docstring literal with a placeholder and SHALL accept only equal trees. <!-- event-driven -->
5. IF a proposed `.py` content changes any non-docstring AST node THEN the system SHALL reject the file and leave the original bytes unchanged. <!-- unwanted-behavior -->
6. WHEN a README content is proposed for an existing file THEN the system SHALL preserve every original line in the proposed content in the same order. <!-- event-driven -->

**Independent Test**: Rodar os testes de `test_guardrails.py` com um arquivo temporário fora da raiz, um `../` em caminho, uma mudança de corpo de função e uma troca de docstring; só a troca de docstring é aceita.

---

### P1: Descoberta de alvos sem LLM ⭐ MVP

**User Story**: Como usuário, quero que o agente saiba exatamente o que falta documentar sem ler o repositório inteiro, para gastar poucos tokens.

**Why P1**: A economia de tokens é decisão explícita do pedido e define a tool principal do agente.

**Acceptance Criteria**:

1. WHEN `encontrar_sem_docstring` runs THEN the system SHALL list every function, method and class in `.py` files without a docstring, including private names. <!-- event-driven -->
2. WHEN `encontrar_sem_docstring` runs THEN the system SHALL exclude files under `.git/`, `.venv/`, `venv/`, `node_modules/` and `logs/`. <!-- event-driven -->
3. The system SHALL report each candidate with its relative path, qualified name, line number and kind. <!-- ubiquitous -->
4. IF a `.py` file cannot be parsed by `ast` THEN the system SHALL report the file as a syntax error candidate and continue scanning. <!-- unwanted-behavior -->

**Independent Test**: Criar um repo temporário com uma função pública sem docstring, um método privado sem docstring, uma função já documentada e um arquivo em `.venv/`; a tool devolve só os dois primeiros.

---

### P1: Agente Groq com tools e skills ⭐ MVP

**User Story**: Como usuário, quero um agente que siga um cargo fixo e um padrão de docstring carregado no prompt, para o resultado ser consistente.

**Why P1**: Realiza a combinação agente + tools + skill que é o objetivo do projeto.

**Acceptance Criteria**:

1. WHEN the agent is created THEN the system SHALL load `prompts/sistema.md` and `prompts/padrao_docstring.md` into the system prompt. <!-- event-driven -->
2. WHEN the agent writes a Python docstring THEN the system SHALL use Google style with a one-line summary and `Args`, `Returns` and `Raises` sections when applicable. <!-- event-driven -->
3. WHEN the agent calls a tool THEN the system SHALL append one JSONL record with timestamp, tool name, arguments and outcome to the run log. <!-- event-driven -->
4. WHILE the agent has not finished the candidate list the system SHALL stop after `max_steps` model steps and report the remaining candidates. <!-- state-driven -->
5. IF `GROQ_API_KEY` is absent THEN the system SHALL exit before any model call with a message naming `GROQ_API_KEY`. <!-- unwanted-behavior -->
6. WHEN a proposed docstring fails AST validation THEN the system SHALL retry that file once with the same model. <!-- event-driven -->
7. IF the retry also fails THEN the system SHALL skip the file, record the rejection reason and continue with the next candidate. <!-- unwanted-behavior -->

**Independent Test**: Com um modelo falso que devolve uma docstring inválida e depois uma válida, confirmar que houve dois chamados, que o arquivo final contém a segunda docstring e que o log tem os dois registros.

---

### P1: CLI com dry-run por padrão ⭐ MVP

**User Story**: Como usuário, quero ver o diff antes de qualquer gravação e confirmar a aplicação, para revisar o que o agente decidiu.

**Why P1**: É a última barreira entre a proposta do modelo e o disco.

**Acceptance Criteria**:

1. WHEN the CLI runs without `--apply` THEN the system SHALL print a unified diff of every proposed change and SHALL write no file. <!-- event-driven -->
2. WHEN `--apply` runs in an interactive terminal THEN the system SHALL ask for confirmation and SHALL write only after an affirmative answer. <!-- event-driven -->
3. WHEN `--yes` is passed with `--apply` THEN the system SHALL write without prompting. <!-- optional-feature -->
4. WHEN no candidate needs documentation THEN the system SHALL print `Nada para documentar` and exit with status 0. <!-- event-driven -->
5. IF a write is rejected by a guardrail THEN the CLI SHALL list the file and the rejection reason in the final summary. <!-- unwanted-behavior -->

**Independent Test**: Rodar a CLI sobre um repo temporário sem `--apply`, conferir que o diff aparece e que `git status` continua limpo; repetir com `--apply --yes` e conferir a gravação.

---

### P2: READMEs na raiz e em subpastas

**User Story**: Como mantenedor, quero READMEs criados e completados com a mesma disciplina das docstrings, para a documentação do repo ficar uniforme.

**Why P2**: O pedido original previa README na segunda versão; o usuário trouxe o escopo para a primeira.

**Acceptance Criteria**:

1. WHEN `encontrar_sem_docstring` scans Markdown THEN the system SHALL list `README.md` files at the root and in subdirectories that miss any required section. <!-- event-driven -->
2. WHEN the agent writes a README THEN the system SHALL use the five sections from `prompts/padrao_readme.md`: Visão geral, Instalação, Uso, Estrutura e Testes. <!-- event-driven -->
3. WHEN an existing README misses a required section THEN the system SHALL insert only the missing sections. <!-- event-driven -->
4. IF an existing README already has all five sections THEN the system SHALL leave that file unchanged. <!-- unwanted-behavior -->
5. WHEN a root or subdirectory contains at least one `.py` file and has no `README.md` THEN the system SHALL create a README candidate with the five required sections. <!-- event-driven -->

**Independent Test**: Repo temporário com um README de duas seções e nenhum README em outra pasta; a execução insere três seções no primeiro e cria o segundo com cinco.

---

### P2: Configuração e rastabilidade

**User Story**: Como usuário, quero parâmetros e logs explícitos, para entender o que o agente fez e limitar seu custo.

**Why P2**: Necessário para operar a ferramenta em repositórios maiores sem perder o histórico de decisões.

**Acceptance Criteria**:

1. WHEN a run ends THEN the system SHALL write `logs/<timestamp>.jsonl` containing every tool-call record and a final summary record. <!-- event-driven -->
2. The system SHALL read the target root, extensions, `max_steps` and model from `config.py` and environment variables. <!-- ubiquitous -->
3. WHEN `max_steps` is reached THEN the system SHALL include the unfinished candidates in the final summary. <!-- event-driven -->

**Independent Test**: Rodar com `max_steps=1` sobre três candidatos e conferir que o resumo final nomeia os dois não processados.

---

## Edge Cases

- IF a target `.py` file is empty THEN the system SHALL report zero candidates for that file.
- IF a target file is not UTF-8 THEN the system SHALL report it as unreadable and continue scanning.
- IF `escrever_arquivo` receives an absolute path outside the root THEN the system SHALL reject it before reading the file.
- IF the Groq API returns HTTP 429 THEN the system SHALL record the failure for that file and continue with the next candidate.
- IF two candidates point to the same function through an import THEN the system SHALL emit one candidate per definition.

---

## Requirement Traceability

Each requirement gets a unique ID for tracking across design, tasks, and validation.

| Requirement ID | Story | Phase | Status |
| -------------- | ----- | ----- | ------ |
| DOC-01 | P1: Guardrails | Design | Pending |
| DOC-02 | P1: Guardrails | Design | Pending |
| DOC-03 | P1: Guardrails | Design | Pending |
| DOC-04 | P1: Guardrails | Design | Pending |
| DOC-05 | P1: Guardrails | Design | Pending |
| DOC-06 | P1: Guardrails | Design | Pending |
| DOC-07 | P1: Descoberta | Design | Pending |
| DOC-08 | P1: Descoberta | Design | Pending |
| DOC-09 | P1: Descoberta | Design | Pending |
| DOC-10 | P1: Descoberta | Design | Pending |
| DOC-11 | P1: Agente | Design | Pending |
| DOC-12 | P1: Agente | Design | Pending |
| DOC-13 | P1: Agente | Design | Pending |
| DOC-14 | P1: Agente | Design | Pending |
| DOC-15 | P1: Agente | Design | Pending |
| DOC-16 | P1: Agente | Design | Pending |
| DOC-17 | P1: Agente | Design | Pending |
| DOC-18 | P1: CLI | Design | Pending |
| DOC-19 | P1: CLI | Design | Pending |
| DOC-20 | P1: CLI | Design | Pending |
| DOC-21 | P1: CLI | Design | Pending |
| DOC-22 | P1: CLI | Design | Pending |
| DOC-23 | P2: READMEs | - | Pending |
| DOC-24 | P2: READMEs | - | Pending |
| DOC-25 | P2: READMEs | - | Pending |
| DOC-26 | P2: READMEs | - | Pending |
| DOC-27 | P2: Configuração | - | Pending |
| DOC-28 | P2: Configuração | - | Pending |
| DOC-29 | P2: Configuração | - | Pending |
| DOC-30 | Edge Cases | - | Pending |
| DOC-31 | Edge Cases | - | Pending |
| DOC-32 | Edge Cases | - | Pending |
| DOC-33 | Edge Cases | - | Pending |
| DOC-34 | Edge Cases | - | Pending |
| DOC-35 | P2: READMEs | - | Pending |

**Coverage:** 35 total, 0 mapped to tasks, 35 unmapped ⚠️

---

## Differences from the source

| Source shows | Product shows | Confirmed |
| ------------ | ------------- | --------- |
| Brief sugere `langchain-anthropic` ou `langchain-openai` | `langchain-groq` e `openai/gpt-oss-20b` | y - usuário: "Groq (gratuito)" e "qualquer alternativa gratuita boa"; AD-001 |
| Brief define "Escopo inicial: só docstrings em `.py`. README e outros formatos ficam para a segunda versão" | READMEs entram na primeira versão | y - usuário: "Incluir no escopo" |
| Brief limita README a `README.md` na estrutura de pastas | READMEs da raiz e de subpastas | y - usuário: "Todos os READMEs" |
| Brief cita "modelo barato ... modelo melhor só se o resultado ficar fraco" | Um retry com o mesmo modelo; sem modelo melhor na v1 | y - usuário delegou a alternativa gratuita |

## Sources

- Brief do usuário "Projeto: Documentador Automático de Repositório" - settle estrutura de pastas, conceitos, ordem de construção e restrição de não alterar lógica
- Respostas do usuário em 2026-11-23 - settle provedor, escopo, estilo, confirmação, falha parcial, logs e READMEs
- https://docs.langchain.com/oss/python/integrations/chat/groq - `ChatGroq`, pacote `langchain-groq`, variável `GROQ_API_KEY`, suporte a tool calling
- https://docs.langchain.com/oss/python/langchain/agents - `create_agent` com `model`, `tools` e `system_prompt`
- https://docs.langchain.com/oss/python/langchain/install - LangChain exige Python 3.10+
- https://console.groq.com/docs/deprecations - Llama 3.1 8B e 3.3 70B encerrados em 16/08/2026 para planos free e developer
- https://console.groq.com/docs/rate-limits - limites do plano gratuito e resposta HTTP 429

---

## Success Criteria

- [ ] Nenhum teste consegue fazer o guardrail aceitar mudança de AST que não seja docstring.
- [ ] A descoberta lista alvos privados e já documentados corretamente, sem chamadas ao LLM.
- [ ] `pytest -q` passa com testes de guardrails, tools, descoberta, agente com modelo falso e CLI.
- [ ] Uma execução sem `--apply` não modifica nenhum arquivo do repositório alvo.
