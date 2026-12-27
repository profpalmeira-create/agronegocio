#!/usr/bin/env bash
# Abre ou atualiza um pedido de aprovacao com um conjunto preparado por separa.py.
# Uso: abre_pedido.sh PASTA BRANCH TITULO   (nunca grava na main)
set -euo pipefail
pasta=$1; branch=$2; titulo=$3
case "$branch" in dados/*) ;; *) echo "branch fora de dados/: $branch"; exit 1;; esac
estado=$(gh pr list --head "$branch" --state all --json state --jq '.[0].state // empty')
if [ "$pasta" = pam ]; then
  # conjunto recusado (pedido fechado sem merge) nao volta sozinho
  [ "$estado" = CLOSED ] && { echo "$branch: conjunto ja recusado"; exit 0; }
  # pedido aberto e main parada: nada a refazer, para nao derrubar a aprovacao. Se a main andou, refaz sobre ela e evita conflito
  if [ "$estado" = OPEN ] && git fetch -q origin "refs/heads/$branch" && [ "$(git rev-parse FETCH_HEAD^)" = "$BASE_SHA" ]; then echo "$branch: pedido ja aberto sobre a main atual"; exit 0; fi
fi
git stash push -q --include-untracked -- site/data 2>/dev/null || true
git switch -q -C "$branch" "$BASE_SHA"
cp -r "saida/$pasta/." .
git add site/data; [ -d registros ] && git add registros
git diff --cached --quiet && { echo "$branch: nada a propor"; exit 0; }
git commit -q -m "$titulo"
git push -q --force origin "HEAD:refs/heads/$branch"
n=$(gh pr list --head "$branch" --state open --json number --jq '.[0].number // empty')
if [ -n "$n" ]; then gh pr edit "$n" --title "$titulo" --body-file "saida/$pasta.md"
else gh pr create --base main --head "$branch" --title "$titulo" --body-file "saida/$pasta.md" ${RASCUNHO:+--draft}; fi
