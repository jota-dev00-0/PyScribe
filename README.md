# Documentador Automático de Repositório

## Visão geral

Ferramenta de linha de comando que encontra funções, métodos, classes e READMEs sem documentação em um repositório Python e propõe docstrings Google style e seções de README usando a Groq. A descoberta é determinística, feita com `ast`, sem chamadas ao modelo. As ferramentas apenas encenam propostas em memória: nenhum arquivo é gravado sem `--apply`. Guardrails rejeitam caminhos fora da raiz, diretórios bloqueados e qualquer alteração de AST que não seja docstring.

## Instalação

Requer Python 3.10 ou superior.

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
```

Defina `GROQ_API_KEY` no `.env` ou no ambiente.

## Uso

Dry-run é o padrão. O comando imprime um diff unificado para cada proposta e não altera o repositório:

```
.venv/bin/python -m src.cli --repo /caminho/do/repositorio
```

Para gravar, peça confirmação interativa ou use `--yes` em execuções não interativas:

```
.venv/bin/python -m src.cli --repo /caminho/do/repositorio --apply
.venv/bin/python -m src.cli --repo /caminho/do/repositorio --apply --yes
```

Outras opções:

```
.venv/bin/python -m src.cli --repo . --max-steps 20 --model openai/gpt-oss-20b
```

| Opção | Função |
| ----- | ------ |
| `--repo` | Raiz do repositório alvo; padrão `.` |
| `--apply` | Grava as propostas após confirmação |
| `--yes` | Dispensa a confirmação quando usado com `--apply` |
| `--max-steps` | Número máximo de chamadas ao modelo |
| `--model` | Modelo Groq usado pelo agente |

Variáveis de ambiente:

| Variável | Função |
| -------- | ------ |
| `GROQ_API_KEY` | Chave da API Groq; sem ela a execução encerra antes de chamar o modelo |
| `GROQ_MODEL` | Modelo padrão quando `--model` não é passado |
| `DOC_REPO` | Raiz padrão quando `--repo` não é passada |
| `DOC_MAX_STEPS` | Limite padrão de chamadas ao modelo |
| `DOC_EXTENSIONS` | Extensões consideradas na varredura |

Cada execução grava `logs/<timestamp>.jsonl` com uma linha por chamada de ferramenta e uma linha final de resumo. O resumo nomeia rejeições e candidatos não processados por `--max-steps`.

## Estrutura

| Caminho | Conteúdo |
| ------- | -------- |
| `src/cli.py` | Parâmetros, dry-run, confirmação, gravação e resumo final |
| `src/agente.py` | Prompt do sistema, modelo Groq e laço de ferramentas com retry e limite de passos |
| `src/descoberta.py` | Varredura de alvos Python e READMEs incompletos ou ausentes |
| `src/guardrails.py` | Validação de caminho, AST e preservação de linhas de README |
| `src/tools.py` | Ferramentas LangChain e estado das propostas |
| `src/config.py` | Configuração por argumento, ambiente e padrão |
| `src/log.py` | Registro JSONL de cada execução |
| `prompts/` | Cargo do agente e padrões de docstring e README |
| `tests/` | Testes unitários e de integração |
| `.specs/` | Especificação, design e tarefas da feature |

## Testes

```
.venv/bin/python -m compileall -q -x '(\.venv|\.git|logs)' .
.venv/bin/python -m pytest -q tests
```
