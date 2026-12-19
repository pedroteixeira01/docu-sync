---
name: update
description: Atualiza a documentação afetada pelas mudanças de código atuais. Use quando o docu-sync avisar docs defasados ou quando pedirem para atualizar docs.
---

# Atualizar docs afetados

Economize tokens: o script já descobriu o que está defasado. Não explore a pasta de docs.

1. Rode `sh "${CLAUDE_PLUGIN_ROOT}/scripts/launch.sh" docs_stale.py`.
   - Saída vazia: responda "Docs em dia." e pare.
   - Só `SEM MAPEAMENTO`: responda "Docs em dia." e cite os arquivos sem mapa em uma linha.
2. **RODAR GERADOR:** rode o gerador se o projeto deixar claro qual é (script no package.json, Makefile etc.); senão, avise. Nunca edite à mão.
3. **REVISÃO MANUAL:** só repasse a lista ao usuário. Nunca abra esses arquivos, nem `.drawio` ou imagens (png, svg, jpg).
4. Se houver linha `LIMITE:`, liste os docs e pergunte antes de continuar.
5. Para cada doc em **DOCS A REVISAR**:
   - Leia **só a seção relevante**: Grep para achar o título, a âncora (`arquivo.md#Seção`) ou o nó do diagrama, depois Read com offset/limit. Nunca leia o doc inteiro se passar de ~150 linhas.
   - Veja o que mudou com `git diff HEAD -- <arquivos>` **apenas dos arquivos de código ligados àquele doc** (os que aparecem depois de `<-`). Se vier vazio (já commitado na branch), use `git diff main...HEAD -- <arquivos>` (ou a branch base).
   - Edite com Edit, em trechos pontuais. Nunca reescreva o arquivo com Write nem use redirecionamento de shell (`>`, `>>`).
   - `(só acrescentar)`: apenas acrescente uma entrada no fim.
   - Diagramas de texto (`.mmd`, `.d2`): altere só os nós e arestas afetados, mantendo estilo e ordem. Se `mmdc` (Mermaid) ou `d2 validate` estiverem instalados, valide a sintaxe; não instale nada.
6. Para cada doc em **REVISAR COM CONFIRMAÇÃO** (regras de negócio): mostre a edição proposta em poucas linhas (antes → depois) e só aplique após o usuário confirmar. Nunca infira regra de negócio que o código não deixe explícita; na dúvida, pergunte.
7. Não atualize doc por mudança que não altera comportamento documentado (refactor interno, renomeação privada, performance sem mudança de contrato). Diga em uma linha que não há impacto e lembre que o commit do Claude precisa de `[skip-docs]`, pois o doc continua listado.
8. Use o subagente `doc-writer` só se houver mais de 3 docs para editar e o usuário tiver aprovado. Passe a ele apenas caminhos, seção e diff resumido, nunca arquivos inteiros. Regras de negócio ficam sempre na conversa principal.
9. Ao final: lista curta "doc → o que mudou". Sem resumo longo.
