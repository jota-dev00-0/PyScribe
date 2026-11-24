# Documentador Automático de Repositório Design

**Spec**: `.specs/features/documentador-automatico/spec.md`
**Status**: Draft

---

## Architecture Overview

O CLI descobre candidatos de forma determinística com `ast`, sem LLM. Só depois cria o agente Groq, que recebe a lista e um arquivo por vez. As ferramentas do agente validam cada proposta nos guardrails e a guardam em memória; nada toca o disco. Ao final, o CLI mostra diffs. Em `--apply`, revalida e grava depois da confirmação.

O laço do agente é próprio, montado sobre `ChatGroq.bind_tools`, e não `create_agent`: assim o contador de passos conta chamadas ao modelo, o retry por arquivo é explícito e cada tool call vira um registro JSONL.

```mermaid
flowchart TD
    A[CLI] --> B[config.load_settings]
    B --> C{GROQ_API_KEY presente?}
    C -- não --> X[Sai com erro nomeando GROQ_API_KEY]
    C -- sim --> D[descoberta.descobrir_candidatos]
    D --> E{Tem candidato documentável?}
    E -- não --> Y[Imprime Nada para documentar, exit 0]
    E -- sim --> F[agente.executar_agente]
    F --> G[ChatGroq.bind_tools]
    G --> H[escrever_arquivo / ler_arquivo / encontrar_sem_docstring]
    H --> I[guardrails: caminho, AST, README]
    I -->|válido| J[Proposta em memória]
    I -->|inválido| K[Rejeição + retry único]
    H --> L[log JSONL por tool call]
    J --> M{--apply?}
    M -- não --> N[Imprime diffs, não grava]
    M -- sim --> O[Revalida propostas]
    O --> P{Confirmação ou --yes?}
    P -- não --> Q[Nenhuma alteração aplicada]
    P -- sim --> R[Grava arquivos]
    N --> S[Resumo final + log finalizado]
    Q --> S
    R --> S
```

O fluxo é sequencial. A descoberta nunca depende do modelo; o modelo nunca escreve; a escrita nunca acontece sem `--apply`.

---

## Code Reuse Analysis

### Existing Components to Leverage

| Component | Location | How to Use |
| --------- | -------- | ---------- |
| Nenhum código de aplicação existente | - | O diretório contém apenas `.specs/`; toda a implementação é nova |
| Biblioteca padrão | Python 3.12 | `ast` para descoberta e comparação, `difflib` para diffs, `argparse`, `pathlib`, `json`, `datetime` |
| `langchain-groq` / `langchain-core` | dependência externa | `ChatGroq`, `SystemMessage`, `HumanMessage`, `AIMessage`, `ToolMessage`, `StructuredTool` |
| `python-dotenv` | dependência externa | Carregar `.env` no CLI, nunca em testes |
| `pytest` | dependência de desenvolvimento | Testes unitários e integração com modelo falso |

### Integration Points

| System | Integration Method |
| ------ | ------------------ |
| Groq API | `ChatGroq(model=..., api_key=...)` com tool calling; sem fallback de modelo |
| Sistema de arquivos do repositório alvo | Leitura UTF-8 e escrita somente depois de validação e confirmação |
| `logs/<timestamp>.jsonl` | Um arquivo por execução, um registro por tool call e um resumo final |

---

## Components

### Configuração

- **Purpose**: Resolver raiz alvo, extensões, `max_steps`, modelo e chave a partir de constantes, ambiente e argumentos.
- **Location**: `src/config.py`
- **Interfaces**:
  - `Settings(repo_root: Path, max_steps: int, model: str, api_key: str | None, log_dir: Path, extensoes: tuple[str, ...])`
  - `load_settings(repo: str | None = None, max_steps: int | None = None, model: str | None = None, env: Mapping[str, str] | None = None) -> Settings` - precedência: argumento, ambiente, padrão.
  - Constantes `GROQ_MODEL`, `DEFAULT_MAX_STEPS`, `IGNORED_DIRS`, `README_SECTIONS`.
- **Dependencies**: `pathlib`, `os`.
- **Reuses**: nada.

### Guardrails

- **Purpose**: Impedir escrita fora da raiz, em diretório bloqueado, ou que altere lógica.
- **Location**: `src/guardrails.py`
- **Interfaces**:
  - `CaminhoForaDaRaiz(Exception)`
  - `CaminhoBloqueado(Exception)`
  - `ConteudoInvalido(Exception)` com `motivo`
  - `resolver_caminho(raiz: Path, caminho: str) -> Path` - resolve e valida raiz, symlink e nomes bloqueados.
  - `validar_python(original: str | None, proposto: str) -> None` - parse dos dois e compara AST sem docstrings.
  - `validar_readme(original: str | None, proposto: str) -> None` - exige as linhas originais como subsequência.
- **Dependencies**: `ast`, `pathlib`.
- **Reuses**: `ast.dump(include_attributes=False)` como comparação canônica.

### Descoberta

- **Purpose**: Listar alvos sem docstring e READMEs incompletos sem usar LLM.
- **Location**: `src/descoberta.py`
- **Interfaces**:
  - `Candidato(caminho: str, nome_qualificado: str, linha: int, tipo: str, detalhe: str = "")`
  - `descobrir_candidatos(raiz: Path) -> list[Candidato]` - varre `.py` e `README.md`, pula `IGNORED_DIRS`.
  - `secoes_ausentes(conteudo: str) -> list[str]`
- **Dependencies**: `ast`, `pathlib`, `config`.
- **Reuses**: `ast.walk`/visita recursiva para nomes qualificados.

### Ferramentas

- **Purpose**: Expor descoberta, leitura e escrita encenada ao agente, registrando cada chamada.
- **Location**: `src/tools.py`
- **Interfaces**:
  - `EstadoExecucao(raiz, registro, propostas, rejeicoes, falhas_por_arquivo)`
  - `Proposta(caminho, original, conteudo, tipo)`
  - `Rejeicao(caminho, motivo)`
  - `estado_novo(raiz: Path, registro: RegistroExecucao) -> EstadoExecucao`
  - `criar_ferramentas(estado: EstadoExecucao) -> list[StructuredTool]`
  - Núcleo testável: `propor_escrita(estado, caminho, conteudo) -> str`, `ler_arquivo(estado, caminho) -> str`, `listar_candidatos(estado) -> str`.
- **Dependencies**: `guardrails`, `descoberta`, `log`, `langchain_core.tools`.
- **Reuses**: mensagens em português como resultado de ferramenta; JSON serializável para o log.

### Agente

- **Purpose**: Carregar prompts, criar `ChatGroq` e conduzir o laço de tool calling com limite, retry e resumo.
- **Location**: `src/agente.py`
- **Interfaces**:
  - `carregar_prompt_sistema(base: Path) -> str` - lê `prompts/sistema.md`, `prompts/padrao_docstring.md`, `prompts/padrao_readme.md`.
  - `criar_modelo(settings: Settings) -> ChatGroq` - levanta `ChaveAusente` quando falta `GROQ_API_KEY`.
  - `executar_agente(modelo, estado, candidatos, max_steps: int) -> ResultadoExecucao` - modelo apenas precisa de `bind_tools` e `invoke`.
  - `ResultadoExecucao(passos: int, restantes: list[Candidato], erros: list[Rejeicao])`
- **Dependencies**: `langchain_core.messages`, `langchain_groq.ChatGroq`, `tools`, `log`.
- **Reuses**: prompts em Markdown como skill carregada no system prompt.

### Log

- **Purpose**: Auditar a execução em JSONL.
- **Location**: `src/log.py`
- **Interfaces**:
  - `RegistroExecucao(diretorio: Path, agora: Callable[[], datetime])`
  - `caminho: Path`
  - `registrar(ferramenta: str, argumentos: dict, resultado: str) -> None`
  - `finalizar(resumo: dict) -> None`
- **Dependencies**: `json`, `datetime`, `pathlib`.
- **Reuses**: nada.

### CLI

- **Purpose**: Orquestrar descoberta, agente, diff, confirmação, escrita e resumo.
- **Location**: `src/cli.py`
- **Interfaces**:
  - `main(argv: list[str] | None = None, env: Mapping[str, str] | None = None, modelo=None, entrada: Callable[[str], str] = input) -> int`
  - `formatar_diff(proposta: Proposta) -> str`
  - `aplicar_propostas(propostas, raiz) -> list[str]` - revalida antes de gravar.
- **Dependencies**: `argparse`, `difflib`, `dotenv`, todos os módulos anteriores.
- **Reuses**: `difflib.unified_diff`.

---

## Data Models

### Candidato

```python
@dataclass(frozen=True)
class Candidato:
    caminho: str            # relativo, com barras "/"
    nome_qualificado: str   # "Classe.metodo" ou "" para README
    linha: int              # 1-based; 0 quando não se aplica
    tipo: str               # function | method | class | readme | syntax_error | ilegivel
    detalhe: str = ""       # seções ausentes ou mensagem de erro
```

### Proposta

```python
@dataclass
class Proposta:
    caminho: str       # relativo
    original: str | None
    conteudo: str
    tipo: str          # python | readme
```

### Rejeicao

```python
@dataclass(frozen=True)
class Rejeicao:
    caminho: str
    motivo: str
```

### Settings

```python
@dataclass(frozen=True)
class Settings:
    repo_root: Path
    max_steps: int
    model: str
    api_key: str | None
    log_dir: Path
    extensoes: tuple[str, ...] = (".py", ".md")
```

**Relationships**: `EstadoExecucao` acumula `Proposta` e `Rejeicao`. `ResultadoExecucao` referencia candidatos restantes e rejeições. O CLI consome propostas do estado, não do modelo.

---

## Error Handling Strategy

| Error Scenario | Handling | User Impact |
| -------------- | -------- | ----------- |
| Caminho fora da raiz, `../`, absoluto externo ou symlink externo | `CaminhoForaDaRaiz` na validação; proposta não é criada | Arquivo aparece no resumo com o motivo |
| `.env`, `.git/`, `.venv/`, `venv/`, `node_modules/`, `logs/` | `CaminhoBloqueado` | Arquivo aparece no resumo com o motivo |
| AST proposta muda corpo, assinatura ou import | `ConteudoInvalido`; original intocado | Retry único, depois arquivo pulado com motivo |
| README remove, reordena ou altera linha original | `ConteudoInvalido` | Retry único, depois pulado |
| `.py` não parseável | Candidato `syntax_error`; varredura continua | Listado no resumo; não vai ao modelo |
| Arquivo não UTF-8 | Candidato `ilegivel`; varredura continua | Listado no resumo |
| Groq responde 429 | Falha registrada para o arquivo; próximo candidato | Execução continua; motivo no resumo |
| `GROQ_API_KEY` ausente | `ChaveAusente` antes de criar o modelo | Mensagem cita `GROQ_API_KEY`; exit 2 |
| Nenhum candidato documentável | Mensagem `Nada para documentar` | Exit 0 |
| Arquivo mudou entre proposta e `--apply` | Revalidação falha | Proposta rejeitada no resumo; nada é gravado para ela |

---

## Risks & Concerns

| Concern | Location (file:line) | Impact | Mitigation |
| ------- | -------------------- | ------ | ---------- |
| Nondeterminismo e custo do modelo gratuito | `src/agente.py` (novo) | Resultado varia; 8k tokens/min e 200k/dia | `max_steps`, retry único, sem fallback e testes com modelo falso |
| Limite de taxa HTTP 429 | `src/agente.py` (novo) | Um arquivo falha no meio do lote | Exceção com 429 vira rejeição e o laço continua (DOC-33) |
| TOCTOU entre validação e escrita | `src/cli.py` (novo) | Gravar conteúdo sobre um arquivo que mudou | Revalidar original no `--apply` imediatamente antes da escrita |
| Symlink apontando para fora | `src/guardrails.py` (novo) | Escrita fora da raiz | `Path.resolve()` na validação e novamente na aplicação |
| Comparação AST ignorar comentários e formatação | `src/guardrails.py` (novo) | Mudanças cosméticas passam, como esperado | Só docstrings são normalizadas; todo nó restante entra no `ast.dump` |
| README com títulos dentro de blocos de código | `src/descoberta.py` (novo) | Seção pode ser considerada presente/ausente errado | Detecção por linha de heading `#`; documentado como limite conhecido |
| Repositórios grandes | `src/descoberta.py` (novo) | Varredura longa | `os.walk` com poda de `IGNORED_DIRS`; nenhum conteúdo de arquivo vai ao modelo |
| Logs sem permissão de escrita | `src/log.py` (novo) | Execução falha ao iniciar | Erro propagado com o caminho do diretório de logs |

> Nenhum código existente foi encontrado para analisar; os riscos acima são do código novo.

---

## Tech Decisions (only non-obvious ones)

| Decision | Choice | Rationale |
| -------- | ------ | --------- |
| Laço do agente | Laço próprio sobre `ChatGroq.bind_tools`, não `create_agent` | Conta chamadas ao modelo para `max_steps`, aplica retry por arquivo e registra cada tool call sem depender de supersteps do grafo |
| Escrita | Ferramenta apenas encena `Proposta`; CLI grava após `--apply` e confirmação | Uma barreira única no disco; AD-002 |
| Normalização de AST | Remover nós de docstring de módulo, função e classe dos dois lados antes de comparar | Aceita inserção e substituição e rejeita qualquer outro nó alterado; AD-003 |
| Preservação de README | Linhas originais como subsequência exata das linhas propostas | Cumpre DOC-06 sem proibir inserções |
| Log | `logs/<timestamp>.jsonl` no diretório de execução | Um arquivo por execução, auditável e ignorado pela varredura |
| Modelo | `ChatGroq` com `openai/gpt-oss-20b`, injetável nos testes | AD-001; testes não chamam a rede |
| `.env` | Carregado só no `main` real, não em `load_settings` | Testes controlam o ambiente explicitamente |

> **Project-level decisions:** AD-004 (ferramentas encenam, CLI grava) e AD-005 (normalização de docstrings) foram registrados em `.specs/STATE.md`.

---
