# todofind

[![PyPI](https://img.shields.io/pypi/v/todofind)](https://pypi.org/project/todofind/) [![Testes](https://github.com/Hazard14000/todofind/actions/workflows/tests.yml/badge.svg)](https://github.com/Hazard14000/todofind/actions/workflows/tests.yml) [![Python](https://img.shields.io/pypi/pyversions/todofind)](https://pypi.org/project/todofind/)

Ferramenta de linha de comando, sem dependências, que encontra comentários `TODO`, `FIXME`, `HACK`, `XXX`, `BUG` e `NOTE` em um projeto.

## Instalação

```bash
pip install todofind
```

Ou direto do código-fonte:

```bash
git clone https://github.com/Hazard14000/todofind
cd todofind
pip install -e .
```

## Uso

```bash
todofind                      # varre a pasta atual
todofind src/                 # varre uma pasta
todofind app.py               # varre um arquivo
todofind -t TODO,FIXME        # só estes marcadores
todofind --summary            # contagem por marcador
todofind --summary --format csv  # colunas tag e count, com total na última linha
todofind --format json        # saída em JSON
todofind --fail-on-found      # código de saída 1 se achar algo (CI)
```

Exemplo de saída:

```
src/app.py:12: [TODO] trocar por constante
src/app.py:40: [FIXME] quebra com None
```

Pastas como `.git`, `node_modules`, `.venv` e `__pycache__` são ignoradas, assim como arquivos binários ou maiores que 1 MB.

## Configuração (`pyproject.toml`)

É possível definir marcadores e pastas ignoradas extras na seção `[tool.todofind]` do `pyproject.toml`:

```toml
[tool.todofind]
tags = ["TODO", "FIXME", "BUG"]
ignore_dirs = ["vendor", "generated"]
```

A opção `-t`/`--tags` na linha de comando sobrescreve `tags` do `pyproject.toml`. As pastas em `ignore_dirs` são somadas à lista padrão.

## Uso em CI (GitHub Actions)

```yaml
- run: pip install todofind
- run: todofind --fail-on-found -t FIXME
```

## Uso com pre-commit

Adicione o repositório à configuração do pre-commit para bloquear commits que
contenham `FIXME`:

```yaml
repos:
  - repo: https://github.com/Hazard14000/todofind
    rev: v0.1.0
    hooks:
      - id: todofind
        args: [--fail-on-found, -t, FIXME]
```

## Desenvolvimento

```bash
pip install -e . pytest
pytest
```

## Contribuindo

Contribuições são bem-vindas, inclusive de quem está começando no open source! Veja o [guia de contribuição](CONTRIBUTING.md) e as [issues para iniciantes](https://github.com/Hazard14000/todofind/labels/good%20first%20issue).

## Licença

MIT
