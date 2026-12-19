# docu-sync

Plugin do Claude Code que mantém a documentação em dia com o código **gastando o mínimo de tokens**.
Scripts (custo zero) descobrem quais docs estão defasados; o modelo só entra para editar trechos pontuais.
Diagramas suportados: **Mermaid** (`.mmd`, `.mermaid`) e **D2** (`.d2`).

Em repositório sem `.claude/docs-map.json` o plugin é inerte: nenhuma saída, nenhum token.

## Requisitos

Python 3.9+ no PATH (somente biblioteca padrão), git e `sh` (no Windows, o Git Bash que o Claude Code já usa).

## Instalação (marketplace interno)

Publique este repositório (ou uma pasta dele) num repositório git e crie nele `.claude-plugin/marketplace.json`:

```json
{ "name": "time-marketplace", "owner": { "name": "Time" },
  "plugins": [ { "name": "docu-sync", "source": "./plugins/docu-sync" } ] }
```

Cada dev roda:

```
claude plugin marketplace add <org/repo ou URL git>
claude plugin install docu-sync@time-marketplace
```

### Windows e `python_command`

Hooks e skill passam por `scripts/launch.sh`, que tenta, nesta ordem: o `python_command` configurado
(`/plugin` → docu-sync), `python3`, `python` e `py -3`, e usa o primeiro que for Python 3.9+. Em geral não é
preciso configurar nada. Defina `python_command` só se o Python do dev tiver outro nome (informe só o executável).
`${user_config.python_command}` **não** é usado direto no `command` do hook: sem configuração prévia o Claude Code
falha com "option isn't set" e o hook deixa de proteger. O Windows precisa do Git Bash (`sh`).

## Configuração por repositório

Copie `templates/docs-map.example.json` para `.claude/docs-map.json` na raiz e ajuste.

- `mappings[].docs` aceita âncora: `arquivo.md#Título da seção`.
- Monorepo: cada pacote pode ter `.claude/docs-map.json` próprio, com caminhos **relativos ao pacote**
  (`mappings`, `ignore`, `appendOnly`, `reviewRequired`, `generated`, `diagrams`). A raiz lista onde procurar em
  `packageConfigs`; só pacotes com arquivos no diff são lidos. Regras de pacote se somam às da raiz.
- Um doc que também mudou no mesmo diff é considerado em dia.

| Campo | Efeito |
|---|---|
| `claudeCommitMode` | `block` (padrão), `warn` ou `off`: commits feitos pelo Claude. |
| `stopHook` | Aviso ao fim de cada resposta (padrão `false`). |
| `gitHook` | `{enabled, block}`: commits manuais. `block: false` só avisa. |
| `appendOnly` | Só acrescentar no fim (changelog, ADR). |
| `reviewRequired` | Modelo propõe e pede confirmação (regras de negócio). |
| `generated` | Só avisa "rode o gerador". |
| `diagrams.text` | Mermaid/D2: o modelo edita pontualmente. |
| `diagrams.manualOnly` | Só listado para revisão humana; o modelo nunca abre. |

## Uso

- `/docu-sync:update` atualiza os docs apontados.
- `python3 scripts/docs_stale.py [--staged] [--json] [--hash]` mostra o que está defasado.
- Commit feito pelo Claude: bloqueado com mensagem curta se houver pendência (docs a editar, a confirmar ou
  a gerar; diagrama manual só informa). Para liberar, inclua `[skip-docs]` na mensagem. O mesmo estado
  pendente tem o aviso completo uma só vez; depois, uma linha.
  Em `git add … && git commit …` ou `commit -a`, o hook olha todas as mudanças, não só o que já está staged.

## Hook de git (commits manuais)

```
python3 <plugin>/scripts/docs_stale.py --install-git-hook      # remover: --uninstall-git-hook
```

- Copia `scripts/` para `.git/docu-sync/`; o hook não depende do caminho do plugin. **Rode o instalador de novo
  depois de atualizar o plugin** para atualizar a cópia.
- Não sobrescreve nada: um `pre-commit` existente é preservado e encadeado; com husky, lefthook, `pre-commit`
  (framework) ou `core.hooksPath` próprio, nada é instalado e o trecho de configuração é impresso.
- Só imprime a lista no terminal; nunca chama modelo. Com `gitHook.block: true`, sai 1 se houver pendência.
- Escape: `DOCS_SYNC_SKIP=1 git commit …` (ou `--no-verify`). `[skip-docs]` não vale aqui, porque a mensagem
  ainda não existe no `pre-commit`.

## Medir o custo

Rode tarefas equivalentes com e sem o plugin e compare `/cost` ao fim de cada sessão. Ajuste `ignore`,
`mappings` e `maxDocsPerRun` pelos falsos positivos antes de publicar para o time.

## Desenvolvimento

```
python -m unittest discover -s tests -v
claude plugin validate .
```
