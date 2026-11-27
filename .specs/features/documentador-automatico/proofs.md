# documentador-automatico proofs

**HEAD**: 8f4693c
**Tree**: clean
**Shell**: /bin/sh
**Result**: 36 pass, 0 fail

| Check | Proof | Result |
| --- | --- | --- |
| C1 | `run unit / test_caminho_fora_da_raiz_rejeitado PASSED` | pass |
| C2 | `run unit / test_symlink_para_fora_rejeitado PASSED` | pass |
| C3 | `run unit / test_arquivos_bloqueados_rejeitados PASSED` | pass |
| C4 | `run unit / test_insercao_de_docstring_aceita PASSED` | pass |
| C5 | `run unit / test_escrever_arquivo_rejeita_python_invalido PASSED` | pass |
| C6 | `run unit / test_readme_com_linha_alterada_rejeitado PASSED` | pass |
| C7 | `run unit / test_descobre_funcoes_classes_e_metodos PASSED` | pass |
| C8 | `run unit / test_ignora_diretorios_de_terceiros PASSED` | pass |
| C9 | `run unit / test_candidato_tem_caminho_nome_linha_tipo PASSED` | pass |
| C10 | `run unit / test_arquivo_com_sintaxe_invalida_reportado PASSED` | pass |
| C11 | `run unit / test_prompts_carregados_no_sistema PASSED` | pass |
| C12 | `run unit / test_docstring_google_style_no_prompt PASSED` | pass |
| C13 | `run unit / test_chamada_de_ferramenta_registrada_em_jsonl PASSED` | pass |
| C14 | `run unit / test_max_steps_para_e_reporta_restantes PASSED` | pass |
| C15 | `run unit / test_sem_api_key_falha_antes_do_modelo PASSED` | pass |
| C16 | `run unit / test_docstring_invalida_tenta_novamente PASSED` | pass |
| C17 | `run unit / test_duas_falhas_pulam_arquivo_e_continuam PASSED` | pass |
| C18 | `run unit / test_dry_run_imprime_diff_sem_gravar PASSED` | pass |
| C19 | `run unit / test_apply_pede_confirmacao PASSED` | pass |
| C20 | `run unit / test_apply_yes_grava_sem_prompt PASSED` | pass |
| C21 | `run unit / test_nada_para_documentar PASSED` | pass |
| C22 | `run unit / test_resumo_lista_rejeicoes PASSED` | pass |
| C23 | `run unit / test_readmes_sem_secoes_listados PASSED` | pass |
| C24 | `run unit / test_readme_criado_com_cinco_secoes PASSED` | pass |
| C25 | `run unit / test_readme_insere_apenas_secoes_ausentes PASSED` | pass |
| C26 | `run unit / test_readme_completo_inalterado PASSED` | pass |
| C27 | `run unit / test_execucao_grava_log_com_resumo PASSED` | pass |
| C28 | `run unit / test_settings_sobrescreve_com_ambiente PASSED` | pass |
| C29 | `run unit / test_resumo_inclui_candidatos_restantes PASSED` | pass |
| C30 | `run unit / test_arquivo_vazio_sem_candidatos PASSED` | pass |
| C31 | `run unit / test_arquivo_nao_utf8_reportado PASSED` | pass |
| C32 | `run unit / test_caminho_absoluto_fora_rejeitado PASSED` | pass |
| C33 | `run unit / test_http_429_registrado_e_continua PASSED` | pass |
| C34 | `run unit / test_uma_candidatura_por_definicao PASSED` | pass |
| C35 | `run unit / test_readme_ausente_em_pasta_com_codigo_listado PASSED` | pass |
| Build | `.venv/bin/python -m compileall -q -x '(\.venv/\.git/logs)' .` | pass |

## Output

`Run unit` - exit 0

```
tests/test_guardrails.py::test_readme_com_linha_alterada_rejeitado PASSED [ 79%]
tests/test_integracao_readme.py::test_readme_criado_com_cinco_secoes PASSED [ 81%]
tests/test_integracao_readme.py::test_readme_insere_apenas_secoes_ausentes PASSED [ 83%]
tests/test_integracao_readme.py::test_readme_completo_inalterado PASSED  [ 84%]
tests/test_log.py::test_registro_tool_call_tem_campos PASSED             [ 86%]
tests/test_log.py::test_resumo_final_no_jsonl PASSED                     [ 88%]
tests/test_log.py::test_arquivos_de_log_distintos_por_execucao PASSED    [ 89%]
tests/test_tools.py::test_escrever_arquivo_apenas_encena_proposta PASSED [ 91%]
tests/test_tools.py::test_escrever_arquivo_rejeita_fora_da_raiz PASSED   [ 93%]
tests/test_tools.py::test_escrever_arquivo_rejeita_diretorio_bloqueado PASSED [ 94%]
tests/test_tools.py::test_escrever_arquivo_rejeita_python_invalido PASSED [ 96%]
tests/test_tools.py::test_escrever_arquivo_rejeita_readme_invalido PASSED [ 98%]
tests/test_tools.py::test_escrever_readme_novo_aceito PASSED             [100%]

============================== 59 passed in 0.92s ==============================
```
