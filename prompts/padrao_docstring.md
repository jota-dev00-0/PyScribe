# Padrão de docstring

Use Google style.

## Estrutura

1. Resumo em uma linha, no imperativo, terminando com ponto.
2. Uma linha em branco.
3. Seções aplicáveis, nesta ordem: `Args`, `Returns`, `Raises`.

## Regras

- Inclua `Args` apenas quando a função ou o método recebe parâmetros.
- Documente cada parâmetro com nome, tipo entre parênteses e descrição.
- Inclua `Returns` apenas quando a função retorna um valor diferente de `None`.
- Inclua `Raises` apenas para exceções levantadas explicitamente pelo corpo.
- Não repita o nome da função no resumo.
- Não descreva detalhes internos que possam mudar sem afetar o contrato.

## Exemplo

```python
def dividir(a: int, b: int) -> float:
    """Divide um número inteiro por outro.

    Args:
        a (int): Numerador.
        b (int): Denominador diferente de zero.

    Returns:
        float: Resultado da divisão.

    Raises:
        ZeroDivisionError: Quando ``b`` é zero.
    """
    return a / b
```
