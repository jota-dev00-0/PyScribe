# Documentador Automático de Repositório verification

**Verdict**: PASS
**Proofs**: `proofs.md` at 0e59a4b
**Verifier**: independent sub-agent (author != verifier)

## Checks

| Check | Test | Holds |
| --- | --- | --- |
| C1 | `tests/test_guardrails.py` `test_caminho_fora_da_raiz_rejeitado` | yes - monkeypatched `Path.read_text` fails if the `../` path is read; exception asserted |
| C2 | `tests/test_guardrails.py` `test_symlink_para_fora_rejeitado` | yes - symlink resolving outside the root raises `CaminhoForaDaRaiz` |
| C3 | `tests/test_guardrails.py` `test_arquivos_bloqueados_rejeitados` | yes - loops all six blocked paths and asserts `CaminhoBloqueado` |
| C4 | `tests/test_guardrails.py` `test_insercao_de_docstring_aceita` | yes - fails if a docstring-only insertion is rejected |
| C5 | `tests/test_tools.py` `test_escrever_arquivo_rejeita_python_invalido` | yes - asserts rejection, unchanged bytes and no staged proposal |
| C6 | `tests/test_guardrails.py` `test_readme_com_linha_alterada_rejeitado` | yes - asserts the altered-line case and a reordered original in the named test |
| C7 | `tests/test_descoberta.py` `test_descobre_funcoes_classes_e_metodos` | yes - exact set of public, private, method and class names plus kinds |
| C8 | `tests/test_descoberta.py` `test_ignora_diretorios_de_terceiros` | yes - exact candidate set with all five ignored directories present |
| C9 | `tests/test_descoberta.py` `test_candidato_tem_caminho_nome_linha_tipo` | yes - full `Candidato` equality plus explicit path and line assertions |
| C10 | `tests/test_descoberta.py` `test_arquivo_com_sintaxe_invalida_reportado` | yes - asserts `syntax_error`, line 1, and that the next file is scanned |
| C11 | `tests/test_agente.py` `test_prompts_carregados_no_sistema` | yes - sentinel strings from all three prompt files are asserted |
| C12 | `tests/test_agente.py` `test_docstring_google_style_no_prompt` | yes - asserts Google style, one-line summary and `Args`/`Returns`/`Raises` |
| C13 | `tests/test_agente.py` `test_chamada_de_ferramenta_registrada_em_jsonl` | yes - asserts `timestamp`, `ferramenta`, `argumentos` and `resultado` in the named record |
| C14 | `tests/test_agente.py` `test_max_steps_para_e_reporta_restantes` | yes - asserts two real model invocations, the step count and the remaining candidates |
| C15 | `tests/test_agente.py` `test_sem_api_key_falha_antes_do_modelo` | yes - asserts `ChaveAusente` and `GROQ_API_KEY` in the message at model creation |
| C16 | `tests/test_agente.py` `test_docstring_invalida_tenta_novamente` | yes - asserts exactly two model calls, both log records and the second content |
| C17 | `tests/test_agente.py` `test_duas_falhas_pulam_arquivo_e_continuam` | yes - two failures, rejection reason and next candidate all asserted |
| C18 | `tests/test_cli.py` `test_dry_run_imprime_diff_sem_gravar` | yes - unified diff markers present and target bytes unchanged |
| C19 | `tests/test_cli.py` `test_apply_pede_confirmacao` | yes - asserts prompt, write after `s` and no write after `n` in the named test |
| C20 | `tests/test_cli.py` `test_apply_yes_grava_sem_prompt` | yes - `entrada` raises if called, and the file is written |
| C21 | `tests/test_cli.py` `test_nada_para_documentar` | yes - exact output, status 0, no model call |
| C22 | `tests/test_cli.py` `test_resumo_lista_rejeicoes` | yes - rejection reason and file name appear in the summary |
| C23 | `tests/test_descoberta.py` `test_readmes_sem_secoes_listados` | yes - root and subdirectory READMEs plus missing section names asserted |
| C24 | `tests/test_integracao_readme.py` `test_readme_criado_com_cinco_secoes` | yes - exact content and all five headings asserted |
| C25 | `tests/test_integracao_readme.py` `test_readme_insere_apenas_secoes_ausentes` | yes - exact content, five headings, no duplicated existing headings |
| C26 | `tests/test_integracao_readme.py` `test_readme_completo_inalterado` | yes - no candidate and bytes unchanged |
| C27 | `tests/test_cli.py` `test_execucao_grava_log_com_resumo` | yes - one JSONL file, a tool-call record and a final summary record |
| C28 | `tests/test_config.py` `test_settings_sobrescreve_com_ambiente` | yes - asserts environment values and argument precedence over them in the named test |
| C29 | `tests/test_cli.py` `test_resumo_inclui_candidatos_restantes` | yes - names both unprocessed candidates and excludes the processed one |
| C30 | `tests/test_descoberta.py` `test_arquivo_vazio_sem_candidatos` | yes - zero candidates for the empty file |
| C31 | `tests/test_descoberta.py` `test_arquivo_nao_utf8_reportado` | yes - `ilegivel` candidate plus continued scan |
| C32 | `tests/test_guardrails.py` `test_caminho_absoluto_fora_rejeitado` | yes - `read_text` monkeypatched to fail if called; rejection asserted |
| C33 | `tests/test_agente.py` `test_http_429_registrado_e_continua` | yes - 429 rejection recorded for `a.py`, proposal for `b.py`, no remaining |
| C34 | `tests/test_descoberta.py` `test_uma_candidatura_por_definicao` | yes - two definitions, two candidates, no per-import duplicate |
| C35 | `tests/test_descoberta.py` `test_readme_ausente_em_pasta_com_codigo_listado` | yes - exact paths and all five sections in `detalhe` |

## Findings

| Finding | Evidence | Fix | Closed |
| --- | --- | --- | --- |
| C13's proof does not hold the `timestamp` part of the check | `tests/test_agente.py:95-101` asserts only `ferramenta`, `argumentos`, `resultado`; `timestamp` is asserted elsewhere at `tests/test_log.py:22` (Log layer, not the named Agente proof) | Assert `registros[0]["timestamp"]` in `test_chamada_de_ferramenta_registrada_em_jsonl` | 0e59a4b |
| C1's "no file read" clause is not held by its proof | `tests/test_guardrails.py:12-17` only asserts the exception; the `read_text` guard lives in `test_caminho_absoluto_fora_rejeitado` at `:28-40`, for an absolute path only | Add the `Path.read_text` monkeypatch to `test_caminho_fora_da_raiz_rejeitado` for the `../` case | 0e59a4b |
| C6's "same order" clause is not held by its proof | `tests/test_guardrails.py:157-162` covers only an altered line; `test_readme_com_linhas_reordenadas_rejeitado` at `:141-146` is green but unnamed by the proof | Name/assert the reorder case in C6's proof | 0e59a4b |
| C14 asserts a self-reported step count, not model invocations | `tests/test_agente.py:118` asserts `resultado.passos == 2` while `modelo.chamadas` is unused there (it is asserted in C16 at `:163`) | Assert `len(modelo.chamadas) == 2` in `test_max_steps_para_e_reporta_restantes` | 0e59a4b |
| C19 proves prompting and writing only for an affirmative answer | `tests/test_cli.py:82-93` passes `"s"`; the negative case at `:96-113` is green but unnamed by the proof | Include `test_apply_confirmacao_negada_nao_grava` in C19's proof or assert both answers in one test | 0e59a4b |
| C28 proves environment precedence but not argument precedence | `tests/test_config.py:17-32` covers `DOC_*`/`GROQ_*`; `test_settings_max_steps_por_argumento` at `:35-49` is green but unnamed by the proof | Name the argument-precedence test in C28's proof | 0e59a4b |
| A third proposal revives a file already skipped after two failures and erases its recorded rejection reason | Own example E2: invalid, invalid, then valid for `a.py` plus valid for `b.py` gave `restantes=[]`, `propostas=['a.py','b.py']`, `rejeicoes=[]`; `src/agente.py:147-150` only pops the queue while `src/tools.py:84-90` clears prior rejections on success | Keep a per-run skip set for files with two failures and ignore/record later proposals for that path instead of clearing its rejection | 0e59a4b |
| The failure counter is cumulative per path, so a second candidate in the same file is skipped after ONE invalid proposal instead of getting its retry | Own example E6: two candidates in `a.py`; after one failure, one success, then one failure, only 3 model calls, `falhas_por_arquivo={'a.py': 2}`, final proposal documents only `um`; `src/tools.py:86` and `src/agente.py:149` | Scope the retry counter to the current candidate attempt (or clear it on a successful proposal) so each candidate gets its one retry | 0e59a4b |

## Own examples

| Rule probed | Unnamed value used | Result |
| --- | --- | --- |
| `max_steps` configuration (DOC-28) | `DOC_MAX_STEPS=0` and `1` via `load_settings` | `0` raises `ValueError: max_steps deve ser maior ou igual a 1`; `1` is accepted — no spec value contradicted |
| Retry/skip after validation failure (DOC-16, DOC-17) | Third proposal for the same file after two invalid ones | Bug: file revived, final proposals `a.py` and `b.py`, rejection list empty — finding above |
| README line preservation (DOC-06) | Original line duplicated in the proposed README | `validar_readme` accepted it; all original lines remain in order, so AC 6 holds; no finding |
| Symlink guardrail (DOC-02) | Symlink resolving inside the root; symlink inside root pointing to in-root `.env` | Inside-root link accepted (spec only bans outside); link to `.env` rejected with `CaminhoBloqueado` — no finding |
| One candidate per definition (DOC-34) | Two undocumented functions in the same `.py` | Two candidates produced; two valid full-file proposals collapsed to one staged proposal containing both docstrings — no finding |
| Retry with same-file candidates (DOC-16) | First candidate fails once then succeeds, second candidate fails once | Bug: second candidate skipped without its retry and left undocumented — finding above |
