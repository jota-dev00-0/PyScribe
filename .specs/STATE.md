# STATE

## Decisions

### AD-001
- **Decision**: O provedor padrão é Groq com o modelo `openai/gpt-oss-20b`, configurável por `GROQ_MODEL` no `.env`.
- **Reason**: Llama 3.1 8B e 3.3 70B saíram do plano gratuito do Groq em 16/08/2026. O usuário delegou a escolha com "Llama mais barato, ou qualquer alternativa gratuita boa"; `gpt-oss-20b` continua gratuito e é o substituto oficial do Llama 3.1 8B.
- **Trade-off**: Modelo aberto com 8.000 tokens/minuto e 200.000 tokens/dia; sem fallback automático para outro modelo.
- **Scope**: `src/config.py`, `src/agente.py`, `requirements.txt`, `.env.example`
- **Date**: 2026-11-23
- **Status**: active

### AD-002
- **Decision**: Nenhuma ferramenta do projeto grava arquivos sem `--apply`; `--apply` pede confirmação interativa e `--yes` a dispensa.
- **Reason**: O usuário escolheu "Dry-run + --apply (Recomendado)" para proteger repositórios alvos.
- **Trade-off**: Um fluxo extra de confirmação em execuções não interativas, resolvido por `--yes`.
- **Scope**: todas as ferramentas de escrita e o CLI
- **Date**: 2026-11-23
- **Status**: active

### AD-003
- **Decision**: O guardrail de `.py` aceita inserção e substituição de docstrings e rejeita qualquer outra alteração de AST.
- **Reason**: O usuário escolheu "Inserção + substituição" mantendo a restrição de não alterar lógica.
- **Trade-off**: Reescrever docstrings existentes permite melhoria, mas exige comparação de AST com docstrings normalizadas.
- **Scope**: `src/guardrails.py`, `src/tools.py`
- **Date**: 2026-11-23
- **Status**: active

### AD-004
- **Decision**: As ferramentas do agente só encenam propostas em memória; a gravação acontece exclusivamente no CLI, depois de `--apply` e da confirmação (ou `--yes`).
- **Reason**: Uma única barreira de disco no CLI evita que o modelo ou uma tool call isolada contorne AD-002.
- **Trade-off**: O estado da execução precisa carregar as propostas até o fim; a revalidação no `--apply` é obrigatória.
- **Scope**: `src/tools.py`, `src/cli.py`
- **Date**: 2026-11-24
- **Status**: active

### AD-005
- **Decision**: A comparação de AST remove os nós de docstring de módulo, função e classe dos dois lados antes de comparar; qualquer diferença restante rejeita a proposta.
- **Reason**: AD-003 aceita inserção e substituição de docstrings; normalizar só o literal não permitiria inserir docstring onde não havia.
- **Trade-off**: Remover uma docstring também passa na comparação; continua sendo mudança restrita a docstring.
- **Scope**: `src/guardrails.py`
- **Date**: 2026-11-24
- **Status**: active

## Handoff

- **Feature**: `.specs/features/documentador-automatico`
- **Phase / Task**: Specify - spec escrito, apresentado ao usuário
- **Completed**: nenhuma tarefa de execução
- **In-progress (file:line)**: `.specs/features/documentador-automatico/spec.md:1`
- **Next step**: receber a aprovação do spec; em seguida escrever `context.md`, `design.md` e `tasks.md`
- **Blockers**: aguardando aprovação do spec
- **Uncommitted files**: `.specs/STATE.md`, `.specs/features/documentador-automatico/spec.md`
- **Branch**: n/a (o diretório ainda não é um repositório git)
