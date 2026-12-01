# todofind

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

## Desenvolvimento

```bash
pip install -e . pytest
pytest
```

## Contribuindo

Contribuições são bem-vindas! Veja issues marcadas com `good first issue`. Ideias para começar:

- ler `.gitignore` para decidir o que ignorar
- saída colorida no terminal
- opção `--exclude` com padrões glob
- suporte a configuração em `pyproject.toml`

## Licença

MIT
