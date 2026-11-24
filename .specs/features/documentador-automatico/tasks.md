# Documentador Automático de Repositório Tasks

## Execution Protocol (MANDATORY -- do not skip)

Implement these tasks with the `tlc-spec-driven` skill: **activate it by name and follow its Execute flow and Critical Rules.** Do not search for skill files by filesystem path. The skill is the source of truth for the full flow (per-task cycle, sub-agent delegation, the walk, check_proofs, the Verifier and the screens sub-agent).

**If the skill cannot be activated, STOP and tell the user - do not proceed without it.**

---

**Design**: `.specs/features/documentador-automatico/design.md`
**Status**: In Progress
**Approved**: 2026-11-24 - user: "Aprovar tudo e executar inline (Recomendado)"
**Build**: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' .`
**Run unit**: `.venv/bin/python -m pytest -v tests`

---

## Test Coverage Matrix

> Generated from codebase, project guidelines, and spec - confirm before Execute. Guidelines found: none (no `AGENTS.md`, `CONTRIBUTING.md`, `pyproject.toml` or test config exist). Strong defaults applied.

| Code Layer | Required Test Type | Coverage Expectation | Location Pattern | Run Command |
| ---------- | ------------------ | -------------------- | ---------------- | ----------- |
| Configuração | unit | Precedência argumento > ambiente > padrão; resolução da raiz | `tests/test_config.py` | `.venv/bin/python -m pytest -q tests/test_config.py` |
| Guardrails | unit | Todos os ramos; ACs de DOC-01..06 e DOC-32; caminhos, AST e README | `tests/test_guardrails.py` | `.venv/bin/python -m pytest -q tests/test_guardrails.py` |
| Descoberta | unit | Todos os ramos; DOC-07..10, DOC-23, DOC-26, DOC-30, DOC-31, DOC-34 | `tests/test_descoberta.py` | `.venv/bin/python -m pytest -q tests/test_descoberta.py` |
| Ferramentas | unit | Todos os ramos; aceitação, rejeição por caminho, AST e README | `tests/test_tools.py` | `.venv/bin/python -m pytest -q tests/test_tools.py` |
| Agente | unit | Chamadas ao modelo falso; prompts, passo máximo, retry, 429 e log | `tests/test_agente.py` | `.venv/bin/python -m pytest -q tests/test_agente.py` |
| Log | unit | Formato do registro, resumo final, arquivo único por execução | `tests/test_log.py` | `.venv/bin/python -m pytest -q tests/test_log.py` |
| CLI | integration | Dry-run, `--apply`, `--yes`, confirmação negada, resumos e log | `tests/test_cli.py` | `.venv/bin/python -m pytest -q tests/test_cli.py` |
| Fluxo README | integration | Criação com cinco seções, inserção apenas das ausentes, completo intocado | `tests/test_integracao_readme.py` | `.venv/bin/python -m pytest -q tests/test_integracao_readme.py` |
| Prompts / README do projeto | none | Apenas gate de build | `prompts/`, `README.md` | build gate only |

## Gate Check Commands

> Generated from codebase - confirm before Execute. Não há linter nem type checker configurados; o build é o `compileall` do Python.

| Gate Level | When to Use | Command |
| ---------- | ----------- | ------- |
| Quick | Após tarefas com testes unitários/integração da área | `.venv/bin/python -m pytest -q <arquivo de teste da tarefa>` |
| Full | Após tarefas que exercitam o fluxo completo | `.venv/bin/python -m pytest -q tests` |
| Build | Última tarefa da fase ou tarefa sem testes | `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' . ; .venv/bin/python -m pytest -q tests` |

---

## Execution Plan

Phases are ordered and run sequentially - each phase completes before the next begins, and tasks within a phase execute in order.

### Phase 1: Foundation

```
T1 → T2 → T3 → T4
```

### Phase 2: Guardrails e Descoberta

```
T4 → T5 → T6 → T7 → T8 → T9
```

### Phase 3: Ferramentas e Agente

```
T9 → T10 → T11 → T12 → T13
```

### Phase 4: CLI e Integração

```
T13 → T14 → T15 → T16 → T17 → T18
```

---

## Task Breakdown

### T1: Declarar dependências e esqueleto do projeto

**What**: Criar `requirements.txt`, `.env.example`, `.gitignore` e `src/__init__.py` com as dependências e exclusões do projeto.
**Where**: `requirements.txt` (mais `.env.example`, `.gitignore`, `src/__init__.py`)
**Depends on**: None
**Reuses**: Nada existente
**Requirement**: infraestrutura

**Done when**:

- [x] `requirements.txt` fixa `langchain`, `langchain-groq`, `python-dotenv` e `pytest`
- [x] `.env.example` documenta `GROQ_API_KEY`, `GROQ_MODEL`, `DOC_REPO`, `DOC_MAX_STEPS` e `DOC_EXTENSIONS`
- [x] `.gitignore` exclui `.venv/`, `__pycache__/`, `.env` e `logs/`
- [x] `src/` é importável como pacote
- [x] Gate check passes: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' .`

**Tests**: none
**Gate**: build

**Commit**: `chore(project): bootstrap dependencies and package layout`

---

### T2: Carregar configuração de ambiente

**What**: Implementar `Settings` e `load_settings` com precedência argumento > ambiente > padrão.
**Where**: `src/config.py`
**Depends on**: T1
**Reuses**: `pathlib`, `os`
**Requirement**: DOC-28

**Done when**:

- [x] `load_settings` resolve `repo_root`, `max_steps`, `model`, `api_key`, `log_dir` e `extensoes`
- [x] Ambiente aceita `DOC_REPO`, `DOC_MAX_STEPS`, `GROQ_MODEL`, `GROQ_API_KEY` e `DOC_EXTENSIONS`
- [x] Argumento explícito vence o ambiente; ausência usa `.`, `20` e `openai/gpt-oss-20b`
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_config.py`
- [x] Test count: 4 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(config): load settings from environment and arguments`

---

### T3: Escrever prompts do agente e padrões de documentação

**What**: Criar `prompts/sistema.md`, `prompts/padrao_docstring.md` e `prompts/padrao_readme.md`.
**Where**: `prompts/sistema.md` (mais `prompts/padrao_docstring.md`, `prompts/padrao_readme.md`)
**Depends on**: T2
**Reuses**: Contexto e decisões do spec
**Requirement**: DOC-11, DOC-12, DOC-24

**Done when**:

- [x] `sistema.md` fixa o cargo: documenta o repositório, nunca altera lógica
- [x] `padrao_docstring.md` define Google style, resumo de uma linha e `Args`, `Returns`, `Raises`
- [x] `padrao_readme.md` define as cinco seções: Visão geral, Instalação, Uso, Estrutura e Testes
- [x] Gate check passes: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' .`

**Tests**: none
**Gate**: build

**Commit**: `docs(prompts): add agent role and documentation standards`

---

### T4: Registrar execução em JSONL

**What**: Implementar `RegistroExecucao` com um arquivo por execução, um registro por tool call e um resumo final.
**Where**: `src/log.py`
**Depends on**: T3
**Reuses**: `json`, `datetime`, `pathlib`
**Requirement**: DOC-27

**Done when**:

- [x] Cada registro tem `timestamp`, `ferramenta`, `argumentos` e `resultado`
- [x] `finalizar` acrescenta um registro `{"tipo": "resumo", ...}`
- [x] Duas execuções no mesmo segundo geram arquivos distintos
- [x] Gate check passes: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' . ; .venv/bin/python -m pytest -q tests`
- [x] Test count: 3 tests pass (no silent deletions)

**Tests**: unit
**Gate**: build

**Commit**: `feat(log): record tool calls as jsonl`

---

### T5: Rejeitar caminhos fora da raiz e diretórios bloqueados

**What**: Implementar `resolver_caminho` e as exceções de caminho em `src/guardrails.py`.
**Where**: `src/guardrails.py`
**Depends on**: T4
**Reuses**: `pathlib.Path.resolve`
**Requirement**: DOC-01, DOC-02, DOC-03, DOC-32

**Done when**:

- [x] Caminho com `../`, absoluto externo ou symlink resolvido para fora levanta `CaminhoForaDaRaiz`
- [x] `.env`, `.git/`, `.venv/`, `venv/`, `node_modules/` e `logs/` levantam `CaminhoBloqueado`
- [x] A validação ocorre antes de qualquer leitura do arquivo alvo
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_guardrails.py`
- [x] Test count: 5 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(guardrails): reject paths outside the target root`

---

### T6: Validar que a mudança em Python é apenas de docstring

**What**: Implementar `validar_python` comparando ASTs sem os nós de docstring.
**Where**: `src/guardrails.py` (modify)
**Depends on**: T5
**Reuses**: `ast.parse`, `ast.dump`
**Requirement**: DOC-04, DOC-05

**Done when**:

- [x] Inserção de docstring em função sem docstring é aceita
- [x] Substituição de docstring existente é aceita
- [x] Mudança de corpo, assinatura, import ou sintaxe inválida levanta `ConteudoInvalido`
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_guardrails.py`
- [x] Test count: 11 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(guardrails): validate python ast ignoring docstrings`

---

### T7: Preservar linhas originais de README

**What**: Implementar `validar_readme` exigindo as linhas originais como subsequência exata.
**Where**: `src/guardrails.py` (modify)
**Depends on**: T6
**Reuses**: `str.splitlines`
**Requirement**: DOC-06

**Done when**:

- [x] README com linhas originais mantidas e seções novas é aceito
- [x] Remover, reordenar ou alterar uma linha original levanta `ConteudoInvalido`
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_guardrails.py`
- [x] Test count: 15 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(guardrails): preserve original readme lines`

---

### T8: Descobrir alvos Python sem docstring

**What**: Implementar `Candidato` e a varredura `ast` de arquivos `.py` com poda de diretórios ignorados.
**Where**: `src/descoberta.py`
**Depends on**: T7
**Reuses**: `ast`, `config.IGNORED_DIRS`
**Requirement**: DOC-07, DOC-08, DOC-09, DOC-10, DOC-30, DOC-31, DOC-34

**Done when**:

- [x] Lista funções, métodos e classes sem docstring, incluindo nomes privados
- [x] Pula `.git/`, `.venv/`, `venv/`, `node_modules/` e `logs/`
- [x] Cada candidato tem caminho relativo, nome qualificado, linha e tipo
- [x] Arquivo com sintaxe inválida vira candidato `syntax_error` e a varredura continua
- [x] Arquivo vazio gera zero candidatos; arquivo não UTF-8 vira candidato `ilegivel`
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_descoberta.py`
- [x] Test count: 7 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(discovery): find undocumented python targets`

---

### T9: Descobrir READMEs incompletos

**What**: Acrescentar à descoberta os `README.md` que não têm as cinco seções obrigatórias.
**Where**: `src/descoberta.py` (modify)
**Depends on**: T8
**Reuses**: `config.README_SECTIONS`
**Requirement**: DOC-23, DOC-26

**Done when**:

- [x] README da raiz e de subpastas com seções ausentes viram candidatos `readme`
- [x] O candidato lista as seções ausentes em `detalhe`
- [x] README com as cinco seções não vira candidato
- [x] Gate check passes: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' . ; .venv/bin/python -m pytest -q tests`
- [x] Test count: 10 tests pass (no silent deletions)

**Tests**: unit
**Gate**: build

**Commit**: `feat(discovery): find incomplete readmes`

---

### T10: Encenar propostas de escrita validadas

**What**: Implementar `EstadoExecucao`, `propor_escrita` e as ferramentas LangChain em `src/tools.py`.
**Where**: `src/tools.py`
**Depends on**: T9
**Reuses**: `guardrails`, `descoberta`, `log`, `StructuredTool`
**Requirement**: DOC-05, DOC-13

**Done when**:

- [x] `escrever_arquivo` valida caminho, AST de Python e preservação de README
- [x] Proposta válida fica em `estado.propostas` e nenhum arquivo é gravado
- [x] Proposta inválida vira `Rejeicao` com motivo e não cria proposta
- [x] Toda chamada de ferramenta é registrada no JSONL
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_tools.py`
- [x] Test count: 6 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(tools): stage validated write proposals`

---

### T11: Carregar prompts e criar o modelo Groq

**What**: Implementar `carregar_prompt_sistema`, `ChaveAusente` e `criar_modelo` em `src/agente.py`.
**Where**: `src/agente.py`
**Depends on**: T10
**Reuses**: `prompts/`, `ChatGroq`, `Settings`
**Requirement**: DOC-11, DOC-15

**Done when**:

- [x] O system prompt contém o conteúdo de `sistema.md` e `padrao_docstring.md` (e `padrao_readme.md`)
- [x] Sem `GROQ_API_KEY`, a criação falha com `ChaveAusente` antes de qualquer chamada ao modelo
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_agente.py`
- [x] Test count: 3 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(agent): load prompts and build the groq model`

---

### T12: Conduzir o laço de ferramentas com limite de passos

**What**: Implementar `executar_agente` com tool calling, limite de passos e registro por chamada.
**Where**: `src/agente.py` (modify)
**Depends on**: T11
**Reuses**: `langchain_core.messages`
**Requirement**: DOC-13, DOC-14, DOC-27, DOC-29, DOC-33

**Done when**:

- [x] O laço chama o modelo no máximo `max_steps` vezes e reporta os candidatos restantes
- [x] Cada tool call gera um registro no JSONL com argumentos e resultado
- [x] Exceção HTTP 429 é registrada para o arquivo e o próximo candidato continua
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_agente.py`
- [x] Test count: 6 tests pass (no silent deletions)

**Tests**: unit
**Gate**: quick

**Commit**: `feat(agent): run the tool loop with a step limit`

---

### T13: Repetir uma vez e pular arquivo inválido

**What**: Adicionar retry único por arquivo e pular após a segunda falha de validação.
**Where**: `src/agente.py` (modify)
**Depends on**: T12
**Reuses**: `Rejeicao` de `src/tools.py`
**Requirement**: DOC-16, DOC-17

**Done when**:

- [x] Primeira proposta inválida gera exatamente mais uma chamada ao modelo
- [x] Segunda falha registra o motivo, pula o arquivo e processa o próximo candidato
- [x] Gate check passes: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' . ; .venv/bin/python -m pytest -q tests`
- [x] Test count: 8 tests pass (no silent deletions)

**Tests**: unit
**Gate**: build

**Commit**: `feat(agent): retry invalid docstrings once`

---

### T14: Imprimir dry-run e tratar a ausência de candidatos

**What**: Implementar `main` com `--repo`, diff unificado por proposta e mensagem `Nada para documentar`.
**Where**: `src/cli.py`
**Depends on**: T13
**Reuses**: `difflib.unified_diff`, `argparse`
**Requirement**: DOC-18, DOC-21

**Done when**:

- [x] Sem `--apply`, imprime um diff unificado para cada proposta e não grava arquivo
- [x] Sem candidatos documentáveis, imprime `Nada para documentar` e retorna 0
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_cli.py`
- [x] Test count: 2 tests pass (no silent deletions)

**Tests**: integration
**Gate**: quick

**Commit**: `feat(cli): print dry-run diffs`

---

### T15: Aplicar mudanças após confirmação

**What**: Implementar `--apply`, confirmação interativa, `--yes` e revalidação antes da escrita.
**Where**: `src/cli.py` (modify)
**Depends on**: T14
**Reuses**: `guardrails`, `pathlib`
**Requirement**: DOC-19, DOC-20, DOC-05

**Done when**:

- [x] `--apply` sem `--yes` pergunta antes de gravar e só grava com resposta afirmativa
- [x] `--apply --yes` grava sem perguntar
- [x] Proposta cujo arquivo original mudou é rejeitada e o arquivo fica intocado
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_cli.py`
- [x] Test count: 6 tests pass (no silent deletions)

**Tests**: integration
**Gate**: quick

**Commit**: `feat(cli): apply changes after confirmation`

---

### T16: Resumir rejeições, restantes e finalizar o log

**What**: Completar o resumo final do CLI e gravar o registro de resumo do JSONL.
**Where**: `src/cli.py` (modify)
**Depends on**: T15
**Reuses**: `RegistroExecucao.finalizar`
**Requirement**: DOC-22, DOC-27, DOC-29

**Done when**:

- [x] Arquivos rejeitados aparecem no resumo com o motivo
- [x] Candidatos não processados por `max_steps` aparecem no resumo
- [x] Toda execução termina com `logs/<timestamp>.jsonl` contendo as tool calls e o resumo
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_cli.py`
- [x] Test count: 9 tests pass (no silent deletions)

**Tests**: integration
**Gate**: quick

**Commit**: `feat(cli): summarize rejections and remaining work`

---

### T17: Cobrir o fluxo de README ponta a ponta

**What**: Testar criação de README com cinco seções, inserção apenas das ausentes e README completo intocado.
**Where**: `tests/test_integracao_readme.py` (novo arquivo de teste)
**Depends on**: T16
**Reuses**: `src/cli.py`, modelo falso
**Requirement**: DOC-23, DOC-24, DOC-25, DOC-26

**Done when**:

- [x] README ausente é criado com Visão geral, Instalação, Uso, Estrutura e Testes
- [x] README com duas seções recebe apenas as três ausentes, sem perder linhas
- [x] README já completo sai sem diff e sem candidato
- [x] Gate check passes: `.venv/bin/python -m pytest -q tests/test_integracao_readme.py`
- [x] Test count: 3 tests pass (no silent deletions)

**Tests**: integration
**Gate**: quick

**Commit**: `test(readme): cover create and insert flows`

---

### T18: Documentar o projeto

**What**: Escrever o `README.md` do próprio Documentador com as cinco seções e instruções de uso.
**Where**: `README.md`
**Depends on**: T17
**Reuses**: `prompts/padrao_readme.md`
**Requirement**: infraestrutura

**Done when**:

- [x] README contém Visão geral, Instalação, Uso, Estrutura e Testes
- [x] Uso documenta `--repo`, `--apply`, `--yes`, `--max-steps` e as variáveis de ambiente
- [x] Gate check passes: `.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' . ; .venv/bin/python -m pytest -q tests`
- [ ] Test count: 59 tests pass (no silent deletions)

**Tests**: none
**Gate**: build

**Commit**: `docs(readme): document the documenter`

---

## Checks

**Run unit**: `.venv/bin/python -m pytest -v tests`

**C1** - Um caminho fora da raiz é rejeitado com `CaminhoForaDaRaiz` e nenhum arquivo é lido (DOC-01, AC 1)
Proof: run unit | test_caminho_fora_da_raiz_rejeitado PASSED

**C2** - Um symlink cujo destino resolve para fora da raiz é rejeitado com `CaminhoForaDaRaiz` (DOC-02, AC 2)
Proof: run unit | test_symlink_para_fora_rejeitado PASSED

**C3** - Escritas em `.env`, `.git/`, `.venv/`, `venv/` e `node_modules/` são rejeitadas (DOC-03, AC 3)
Proof: run unit | test_arquivos_bloqueados_rejeitados PASSED

**C4** - Inserir uma docstring em uma função sem docstring é aceito, com ASTs iguais após normalização (DOC-04, AC 4)
Proof: run unit | test_insercao_de_docstring_aceita PASSED

**C5** - Mudar o corpo de uma função é rejeitado e os bytes originais permanecem intactos (DOC-05, AC 5)
Proof: run unit | test_escrever_arquivo_rejeita_python_invalido PASSED

**C6** - Um README proposto que altera uma linha original é rejeitado; todas as linhas originais permanecem na mesma ordem (DOC-06, AC 6)
Proof: run unit | test_readme_com_linha_alterada_rejeitado PASSED

**C7** - A descoberta lista funções, métodos e classes sem docstring, incluindo nomes privados (DOC-07, AC 1)
Proof: run unit | test_descobre_funcoes_classes_e_metodos PASSED

**C8** - A descoberta exclui `.git/`, `.venv/`, `venv/`, `node_modules/` e `logs/` (DOC-08, AC 2)
Proof: run unit | test_ignora_diretorios_de_terceiros PASSED

**C9** - Cada candidato traz caminho relativo, nome qualificado, linha e tipo (DOC-09, AC 3)
Proof: run unit | test_candidato_tem_caminho_nome_linha_tipo PASSED

**C10** - Um `.py` não parseável é reportado como candidato `syntax_error` e a varredura continua (DOC-10, AC 4)
Proof: run unit | test_arquivo_com_sintaxe_invalida_reportado PASSED

**C11** - O system prompt contém `prompts/sistema.md` e `prompts/padrao_docstring.md` (DOC-11, AC 1)
Proof: run unit | test_prompts_carregados_no_sistema PASSED

**C12** - O padrão carregado exige Google style com resumo e seções `Args`, `Returns`, `Raises` (DOC-12, AC 2)
Proof: run unit | test_docstring_google_style_no_prompt PASSED

**C13** - Cada tool call gera um registro JSONL com timestamp, ferramenta, argumentos e resultado (DOC-13, AC 3)
Proof: run unit | test_chamada_de_ferramenta_registrada_em_jsonl PASSED

**C14** - O agente para após `max_steps` chamadas ao modelo e informa os candidatos restantes (DOC-14, AC 4)
Proof: run unit | test_max_steps_para_e_reporta_restantes PASSED

**C15** - Sem `GROQ_API_KEY` o sistema falha antes de qualquer chamada ao modelo, nomeando a variável (DOC-15, AC 5)
Proof: run unit | test_sem_api_key_falha_antes_do_modelo PASSED

**C16** - Uma docstring inválida gera exatamente um retry com o mesmo modelo (DOC-16, AC 6)
Proof: run unit | test_docstring_invalida_tenta_novamente PASSED

**C17** - Se o retry também falha, o arquivo é pulado, o motivo é registrado e o próximo candidato segue (DOC-17, AC 7)
Proof: run unit | test_duas_falhas_pulam_arquivo_e_continuam PASSED

**C18** - Sem `--apply`, o CLI imprime diff unificado de cada proposta e não grava nenhum arquivo (DOC-18, AC 1)
Proof: run unit | test_dry_run_imprime_diff_sem_gravar PASSED

**C19** - `--apply` pergunta antes de gravar e só grava depois de resposta afirmativa (DOC-19, AC 2)
Proof: run unit | test_apply_pede_confirmacao PASSED

**C20** - `--apply --yes` grava sem perguntar (DOC-20, AC 3)
Proof: run unit | test_apply_yes_grava_sem_prompt PASSED

**C21** - Sem candidatos documentáveis, imprime `Nada para documentar` e retorna 0 (DOC-21, AC 4)
Proof: run unit | test_nada_para_documentar PASSED

**C22** - Uma escrita rejeitada aparece no resumo final com o motivo (DOC-22, AC 5)
Proof: run unit | test_resumo_lista_rejeicoes PASSED

**C23** - READMEs da raiz e de subpastas com seção obrigatória ausente são listados (DOC-23, AC 1)
Proof: run unit | test_readmes_sem_secoes_listados PASSED

**C24** - Um README criado contém as cinco seções: Visão geral, Instalação, Uso, Estrutura e Testes (DOC-24, AC 2)
Proof: run unit | test_readme_criado_com_cinco_secoes PASSED

**C25** - Um README existente recebe apenas as seções ausentes (DOC-25, AC 3)
Proof: run unit | test_readme_insere_apenas_secoes_ausentes PASSED

**C26** - Um README com as cinco seções permanece sem alteração (DOC-26, AC 4)
Proof: run unit | test_readme_completo_inalterado PASSED

**C27** - Toda execução grava `logs/<timestamp>.jsonl` com as tool calls e o resumo final (DOC-27, AC 1)
Proof: run unit | test_execucao_grava_log_com_resumo PASSED

**C28** - `load_settings` lê raiz, extensões, `max_steps` e modelo do ambiente e dos argumentos (DOC-28, AC 2)
Proof: run unit | test_settings_sobrescreve_com_ambiente PASSED

**C29** - Ao atingir `max_steps`, o resumo final nomeia os candidatos não processados (DOC-29, AC 3)
Proof: run unit | test_resumo_inclui_candidatos_restantes PASSED

**C30** - Um arquivo `.py` vazio gera zero candidatos (DOC-30, edge case)
Proof: run unit | test_arquivo_vazio_sem_candidatos PASSED

**C31** - Um arquivo não UTF-8 é reportado como ilegível e a varredura continua (DOC-31, edge case)
Proof: run unit | test_arquivo_nao_utf8_reportado PASSED

**C32** - Um caminho absoluto fora da raiz é rejeitado antes de ler o arquivo (DOC-32, edge case)
Proof: run unit | test_caminho_absoluto_fora_rejeitado PASSED

**C33** - HTTP 429 é registrado para o arquivo e o próximo candidato continua (DOC-33, edge case)
Proof: run unit | test_http_429_registrado_e_continua PASSED

**C34** - Cada definição gera no máximo um candidato, sem duplicar por import (DOC-34, edge case)
Proof: run unit | test_uma_candidatura_por_definicao PASSED

**C35** - Pasta com ao menos um `.py` e sem `README.md` vira candidato com as cinco seções; pasta sem código não (DOC-35, AC 5)
Proof: run unit | test_readme_ausente_em_pasta_com_codigo_listado PASSED

---

## Handoff

The feature's live state, written as it happens - a compaction gives no warning.

**Settled mid-build:** README ausente em subpasta: usuário escolheu "Pastas com código e a raiz (Recomendado)" em 2026-11-24 - cria na raiz e em toda subpasta com ao menos um `.py`; pastas sem código ficam de fora (DOC-35)
**Dispatched:** Verifier independente (author != verifier) em HEAD 2efd90c - retornado; achados fechados em 0e59a4b
**Walked:** não se aplica - a feature é uma CLI, sem tela; cada Independent Test é coberto pela suíte automatizada

---

## Phase Execution Map

Visual representation of task ordering. Phases run in sequence, and tasks within a phase run in order:

```
Phase 1: T1 → T2 → T3 → T4
Phase 2: T4 → T5 → T6 → T7 → T8 → T9
Phase 3: T9 → T10 → T11 → T12 → T13
Phase 4: T13 → T14 → T15 → T16 → T17 → T18
```

Execution is strictly sequential - there is no intra-phase parallelism. A single agent (or batch worker) works one task at a time, in order.

---

## Task Granularity Check

| Task | Scope | Status |
| ---- | ----- | ------ |
| T1: Dependências e esqueleto | 1 configuração de projeto | ✅ Granular |
| T2: Configuração | 1 módulo | ✅ Granular |
| T3: Prompts | 3 arquivos de prompt coesos | ✅ Granular |
| T4: Log | 1 módulo | ✅ Granular |
| T5: Guardrails de caminho | 1 função + exceções no mesmo módulo | ✅ Granular |
| T6: Guardrails de AST | 1 função no mesmo módulo | ✅ Granular |
| T7: Guardrails de README | 1 função no mesmo módulo | ✅ Granular |
| T8: Descoberta Python | 1 módulo | ✅ Granular |
| T9: Descoberta README | 1 função no mesmo módulo | ✅ Granular |
| T10: Ferramentas | 1 módulo | ✅ Granular |
| T11: Prompts e modelo | 2 funções coesas no mesmo módulo | ✅ Granular |
| T12: Laço do agente | 1 função no mesmo módulo | ✅ Granular |
| T13: Retry do agente | 1 ramo no mesmo módulo | ✅ Granular |
| T14: CLI dry-run | 1 comando | ✅ Granular |
| T15: CLI apply | 1 comando | ✅ Granular |
| T16: CLI resumo e log | 1 comando | ✅ Granular |
| T17: Teste de integração README | 1 arquivo de teste | ✅ Granular |
| T18: README do projeto | 1 arquivo | ✅ Granular |

---

## Diagram-Definition Cross-Check

| Task | Depends On (task body) | Diagram Shows | Status |
| ---- | ---------------------- | ------------- | ------ |
| T1 | None | início | ✅ |
| T2 | T1 | T1 → T2 | ✅ |
| T3 | T2 | T2 → T3 | ✅ |
| T4 | T3 | T3 → T4 | ✅ |
| T5 | T4 | T4 → T5 | ✅ |
| T6 | T5 | T5 → T6 | ✅ |
| T7 | T6 | T6 → T7 | ✅ |
| T8 | T7 | T7 → T8 | ✅ |
| T9 | T8 | T8 → T9 | ✅ |
| T10 | T9 | T9 → T10 | ✅ |
| T11 | T10 | T10 → T11 | ✅ |
| T12 | T11 | T11 → T12 | ✅ |
| T13 | T12 | T12 → T13 | ✅ |
| T14 | T13 | T13 → T14 | ✅ |
| T15 | T14 | T14 → T15 | ✅ |
| T16 | T15 | T15 → T16 | ✅ |
| T17 | T16 | T16 → T17 | ✅ |
| T18 | T17 | T17 → T18 | ✅ |

---

## Test Co-location Validation

| Task | Code Layer Created/Modified | Matrix Requires | Task Says | Status |
| ---- | --------------------------- | --------------- | --------- | ------ |
| T1 | Configuração de projeto | none | none | ✅ OK |
| T2 | Configuração | unit | unit | ✅ OK |
| T3 | Prompts | none | none | ✅ OK |
| T4 | Log | unit | unit | ✅ OK |
| T5 | Guardrails | unit | unit | ✅ OK |
| T6 | Guardrails | unit | unit | ✅ OK |
| T7 | Guardrails | unit | unit | ✅ OK |
| T8 | Descoberta | unit | unit | ✅ OK |
| T9 | Descoberta | unit | unit | ✅ OK |
| T10 | Ferramentas | unit | unit | ✅ OK |
| T11 | Agente | unit | unit | ✅ OK |
| T12 | Agente | unit | unit | ✅ OK |
| T13 | Agente | unit | unit | ✅ OK |
| T14 | CLI | integration | integration | ✅ OK |
| T15 | CLI | integration | integration | ✅ OK |
| T16 | CLI | integration | integration | ✅ OK |
| T17 | Fluxo README | integration | integration | ✅ OK |
| T18 | README do projeto | none | none | ✅ OK |
