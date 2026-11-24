# Documentador Automático de Repositório Context

**Gathered:** 2026-11-23
**Spec:** `.specs/features/documentador-automatico/spec.md`
**Status:** Ready for design

---

## Feature Boundary

Documentar funções, classes, métodos e READMEs de um repositório alvo sem alterar lógica. Dry-run por padrão, gravação só com `--apply`. Fora do escopo: outros formatos, `docs/`, modelos pagos e operações remotas.

---

## Implementation Decisions

### Provedor e modelo

- Usuário: "Groq (gratuito)".
- Usuário: "Llama mais barato, ou qualquer alternativa gratuita boa".
- Llama 3.1 8B e 3.3 70B foram descontinuados no plano gratuito em 16/08/2026. Escolha delegada: `openai/gpt-oss-20b`, configurável por `GROQ_MODEL`. Registrado em AD-001.
- Sem fallback automático entre modelos; um retry com o mesmo modelo quando a validação falha.

### Alvos de documentação

- Usuário: "Todas sem docstring" - inclui privadas, métodos e funções em `tests/`.
- Usuário: "Inserção + substituição" no guardrail - pode trocar docstrings existentes, nunca lógica. Registrado em AD-003.
- Usuário: "Google style (Recomendado)" para o formato da docstring.

### Escrita e confirmação

- Usuário: "Dry-run + --apply (Recomendado)" - diff por padrão, confirmação no terminal, `--yes` para pular. Registrado em AD-002.
- Usuário: "Pular e continuar (Recomendado)" quando um arquivo falha; a falha aparece no resumo final.

### READMEs

- Usuário: "Incluir no escopo" - README entra na primeira versão, apesar do item 6 do brief.
- Usuário: "Todos os READMEs" - raiz e subpastas; não inclui `docs/`.
- Usuário: "Cria e completa (Recomendado)" - cria quando falta, insere seções ausentes sem apagar conteúdo.
- Usuário: "Visão geral, instalação, uso, estrutura, testes (Recomendado)" - cinco seções obrigatórias.

### Testes e logs

- Usuário: "pytest unit + LLM falso (Recomendado)" - testes unitários puros e integração com modelo falso.
- Usuário: "JSONL por execução (Recomendado)" - `logs/<timestamp>.jsonl`, um registro por tool call e um resumo final.

### Agent's Discretion

- Modelo Groq específico dentro do plano gratuito, desde que suporte tool calling.
- Nomes de funções, estrutura interna dos módulos e biblioteca de diff.
- Para onde o limite de passos é aplicado no grafo do agente.

### Declined / Undiscussed Gray Areas → Assumptions

- Nenhuma área foi recusada. Os padrões de runtime (diretório alvo padrão `.`, diretórios ignorados, pré-requisito de git local) estão na tabela de premissas do spec.

---

## Specific References

- "Você documenta o repositório, nunca altera lógica" - cargo do agente em `prompts/sistema.md`.
- Ordem de construção do brief: guardrails e tools primeiro, depois skills, agente, CLI, limites e logs.
- Skill como arquivo `.md` carregado no prompt.

---

## Deferred Ideas

- Modelo melhor como fallback de qualidade quando o resultado ficar fraco.
- Documentação de arquivos em `docs/` e de outros formatos.
- Carregamento sob demanda das skills para economizar tokens.
- Envio de relatório para serviço externo.
