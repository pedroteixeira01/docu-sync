# docu-sync

[English](README.md) | **Português (Brasil)**

Plugin do Claude Code que mantém a documentação sincronizada com o código **gastando o mínimo possível de tokens**.
Scripts (custo zero) descobrem quais docs estão desatualizados; o modelo só entra para editar trechos pontuais.
Diagramas suportados: **Mermaid** (`.mmd`, `.mermaid`) e **D2** (`.d2`).

Em um repositório sem `.claude/docs-map.json` o plugin fica inerte: sem saída, sem tokens.

## Requisitos

Python 3.9+ no PATH (apenas biblioteca padrão), git e `sh` (no Windows, o Git Bash que o Claude Code já usa).

## Instalação (pelo GitHub)

Este repositório é o seu próprio marketplace (`.claude-plugin/marketplace.json`). Cada dev executa:

```
claude plugin marketplace add pedroteixeira01/docu-sync
claude plugin install docu-sync@docu-sync
```

Para um fork privado, use a URL git (`git@github.com:<org>/docu-sync.git`); o Claude Code usa as credenciais git
que o dev já tem. Para atualizar depois: `claude plugin marketplace update docu-sync`.

### Windows e `python_command`

Os hooks e a skill passam por `scripts/launch.sh`, que tenta, nesta ordem: o `python_command` configurado
(`/plugin` → docu-sync), `python3`, `python` e `py -3`, e usa o primeiro que for Python 3.9+. Normalmente você não
precisa configurar nada. Defina `python_command` apenas se o Python do dev tiver outro nome (informe só o
executável). `${user_config.python_command}` **não** é usado diretamente no `command` do hook: sem configuração
prévia o Claude Code falha com "option isn't set" e o hook deixa de proteger. No Windows é necessário o Git Bash (`sh`).

## Configuração por repositório

Copie `templates/docs-map.example.json` para `.claude/docs-map.json` na raiz e ajuste.

- `mappings[].docs` aceita uma âncora: `arquivo.md#Título da seção`.
- Monorepo: cada pacote pode ter seu próprio `.claude/docs-map.json`, com caminhos **relativos ao pacote**
  (`mappings`, `ignore`, `appendOnly`, `reviewRequired`, `generated`, `diagrams`). A raiz lista onde procurar em
  `packageConfigs`; só são lidos os pacotes com arquivos no diff. As regras do pacote se somam às da raiz.
- Um doc que também mudou no mesmo diff é considerado atualizado.
- `UNMAPPED` ignora arquivos que raramente precisam de docs (dotfiles, lockfiles, `package.json`, `pyproject.toml`,
  configs, `Dockerfile`, markdown, testes). Um mapeamento explícito continua disparando para eles.
- **Faça commit da config.** Se o seu `.gitignore` tem `.claude/`, a config não pode ser commitada e as configs de
  pacote não são descobertas. Troque por `.claude/*` mais `!.claude/docs-map.json` (a negação não funciona com
  `.claude/`, porque o git ignora o diretório inteiro).
- A skill só sincroniza docs: nunca roda formatadores, linters, testes ou instalações, e edita apenas os docs que o
  script lista. Se o seu repo verifica a formatação dos docs (ex.: prettier), rode você mesmo depois.

| Campo | Efeito |
|---|---|
| `baseBranch` | Branch contra a qual comparar o diff. Padrão: a branch padrão do remoto (`origin/HEAD`), depois `main`/`master`. Defina se o seu time trabalha em `dev`/`develop` e essa não é a padrão do remoto. |
| `claudeCommitMode` | `block` (padrão), `warn` ou `off`: commits feitos pelo Claude. |
| `stopHook` | Aviso ao fim de cada resposta (padrão `false`). |
| `gitHook` | `{enabled, block}`: commits manuais. `block: false` só avisa. |
| `appendOnly` | Só acrescenta no final (changelog, ADR). |
| `reviewRequired` | O modelo propõe e pede confirmação (regras de negócio). |
| `generated` | Apenas avisa "rode o gerador". |
| `diagrams.text` | Mermaid/D2: o modelo edita em pontos específicos. |
| `diagrams.manualOnly` | Apenas listados para revisão humana; o modelo nunca os abre. |

## Uso

- `/docu-sync:update` atualiza os docs que foram sinalizados.
- `python3 scripts/docs_stale.py [--staged] [--json] [--hash]` mostra o que está desatualizado.
- Commit feito pelo Claude: bloqueado com uma mensagem curta se houver algo pendente (docs a editar, confirmar ou
  gerar; um diagrama manual apenas informa). Para liberar, inclua `[skip-docs]` na mensagem. O mesmo estado
  pendente recebe o aviso completo uma única vez; depois disso, uma linha.
  Com `git add … && git commit …` ou `commit -a`, o hook olha todas as mudanças, não só o que já está staged.

## Git hook (commits manuais)

```
python3 <plugin>/scripts/docs_stale.py --install-git-hook      # remover: --uninstall-git-hook
```

- Copia `scripts/` para `.git/docu-sync/`; o hook não depende do caminho do plugin. **Rode o instalador de novo
  depois de atualizar o plugin** para renovar a cópia.
- Não sobrescreve nada: um `pre-commit` existente é preservado e encadeado; com husky, lefthook, `pre-commit`
  (o framework) ou um `core.hooksPath` próprio, nada é instalado e o trecho de configuração é impresso.
- Só imprime a lista no terminal; nunca chama um modelo. Com `gitHook.block: true`, sai com código 1 se houver
  algo pendente.
- Escape: `DOCS_SYNC_SKIP=1 git commit …` (ou `--no-verify`). `[skip-docs]` não vale aqui, porque a mensagem
  ainda não existe no `pre-commit`.

## Medindo o custo

Medido em 23/12/2026 com Claude Sonnet, em `claude -p`, comparando `/docu-sync:update` com um prompt simples
("atualize os docs das minhas mudanças não commitadas, edições mínimas, sem formatadores"). Cada tarefa é um commit
real de três projetos privados (3 a 15 arquivos de código alterados, 17 a 149 arquivos de doc): o repo é resetado
para o commit pai, as mudanças de código são aplicadas sem commit e os docs ficam desatualizados. O custo é em USD
por tarefa, média de 3 execuções.

| Tarefa (commit real) | Com plugin | Sem plugin | Variação |
|---|---|---|---|
| Mudança de Terraform, 2 docs a atualizar | 0,198 | 0,248 | -20% |
| Mudança no fluxo de SSO, 3 docs a atualizar | 0,167 | 0,186 | -10% |
| Integração SAP + variável de ambiente, 3 docs | 0,114 | 0,128 | -11% |
| Regras de permissão, 1 doc | 0,100 | 0,095 | +5% |
| Tela de perfil web, 1 doc | 0,147 | 0,130 | +13% |
| **Média, docs desatualizados** | **0,145** | **0,157** | **-8%** |
| **Média, docs já atualizados** (2 tarefas, 2 execuções cada) | **0,071** | **0,116** | **-39%** |

O que os dados dizem:

- **Quando os docs estão desatualizados a economia é pequena (cerca de 8%) e está dentro do ruído.** As duas
  abordagens leem o mesmo diff e editam os mesmos docs. Não espere que o plugin torne uma atualização real de docs
  muito mais barata.
- **Quando nada precisa ser atualizado, é claramente mais barato, e mais seguro.** Sem o plugin, o modelo editou
  docs que já estavam corretos em 4 de 4 execuções; com ele, em 0 de 4. O hook de commit em si não gasta tokens
  nesse caso.
- **Mesma cobertura.** As duas abordagens editaram os docs que o humano editou no commit real, com conteúdo
  equivalente, exceto que 1 de 3 execuções com o plugin na tarefa de permissões propôs a edição da regra de negócio
  e esperou confirmação (por design) em vez de aplicá-la. Sem o plugin, o modelo também editou docs fora do conjunto
  do humano (ex.: uma spec sem relação em 3 de 3 execuções de Terraform). O script lista alguns docs que um humano
  não tocou, e o modelo então os deixa corretamente em paz.
- **Escopo.** Em 14 de 19 execuções sem o plugin, o modelo tentou reescrever docs via heredocs de `python3`
  (bloqueado por permissões, o que custou turnos extras); o plugin nunca fez isso. Nenhuma das abordagens rodou
  formatador ou testes.
- **Overhead de instalá-lo:** cerca de 120 tokens em cache por sessão (a listagem da skill); uma diferença de custo
  medida de menos de US$ 0,001 em um prompt ocioso. O script em si roda em milissegundos (83 ms em um repo de 2.500
  arquivos).

Os scripts e os dados publicados das execuções estão em [`bench/`](bench/) para você repetir isso nos seus repos.

Ressalvas: um modelo, n pequeno (15 execuções com docs desatualizados por abordagem), diffs pequenos, e os
mapeamentos foram escritos por nós depois de ver o commit. A economia real depende de `ignore`, `mappings` e
`maxDocsPerRun`; ajuste-os nos falsos positivos antes de publicar para o time. Ao reproduzir com `claude -p`, não
coloque `Read`, `Grep` ou `Glob` em `--allowedTools`: isso faz o `grep` do shell com `\|` retornar vazio em
silêncio, o que parece "sem impacto" e distorce as duas abordagens.

## Desenvolvimento

```
python -m unittest discover -s tests -v
claude plugin validate .
```
