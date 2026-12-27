# Antes de ligar a automação

O código confere muita coisa, mas não garante sozinho que só o Eduardo aprova. Essa garantia vem das configurações do GitHub, e hoje elas não existem: a `main` está desprotegida e o Pages, desligado. Cada passo abaixo é do Eduardo. Os nomes dos menus podem variar.

## B1. Só o Eduardo aprova, e antes da `main`

1. **Conta dos agentes.** Claude e ChatGPT conectados por uma conta própria, com acesso de escrita e sem administração. A conta do Eduardo sai das duas ferramentas, e nenhum token dela fica guardado nelas. Enquanto isso não ocorrer, nada adianta: o pedido sai em nome dele, e ninguém aprova o próprio pedido.
2. **CODEOWNERS.** Copiar `automacao/CODEOWNERS` para `.github/CODEOWNERS`. Ele torna o Eduardo o único dono de todos os arquivos, inclusive dos fluxos e do próprio CODEOWNERS.
3. **Regra da `main`** (Settings, Rules, Rulesets), ativa e **sem ninguém na lista de exceções, nem administrador**:
   - exigir pull request, com 1 aprovação e revisão do dono do código;
   - cancelar a aprovação quando houver commit novo e exigir que o último envio seja aprovado por outra pessoa;
   - exigir as verificações `integridade` e `decisao-do-titular`, com o GitHub Actions como origem e a branch atualizada com a `main`;
   - bloquear exclusão e envio forçado.
4. **Forma de merge** (Settings, General, Pull Requests): permitir só merge commit ou squash. Desligar rebase, merge automático e fila de merge, porque `confere_aprovacao.py` não os reconhece.

## B2. Publicação

1. **Pages** (Settings, Pages): origem "GitHub Actions". **Não usar publicação por branch junto com a automação**, porque ela ignora `confere_aprovacao.py`. Se houver publicação manual provisória pela branch `publicacao-estatica`, proteger essa branch com regra própria e desligá-la ao mudar para o Actions.
2. **Ambiente `github-pages`** (Settings, Environments): publicação só a partir da `main`; Eduardo como único revisor; sem permissão para administrador pular a revisão.
3. **"Prevent self-review" desligado** nesse ambiente. Quem faz o merge dispara a publicação; se for o Eduardo e a opção estiver ligada, ele não consegue liberar. Conferir no ensaio.

## B3. Actions

1. Settings, Actions, General: permissão padrão do token só de leitura; permitir que o Actions crie pull requests. A mesma opção permite que ele aprove, e por isso a regra B1 precisa existir antes: a aprovação do robô não conta como a do dono do código.
2. Pedido aberto pelo robô pode ficar à espera de **"Approve workflows to run"**. Clicar ali só autoriza a verificação a rodar; não aprova os dados.
3. As verificações só aparecem na lista da regra depois de rodar uma vez. Rodar primeiro em um pedido de teste e só então torná-las obrigatórias.

## Ordem para ligar

1. Integrar este pedido. Ele foi aberto pela conta do Eduardo e, por isso, fica antes do marco.
2. Criar a conta dos agentes e trocar as conexões.
3. Pela conta nova, abrir o pedido que copia os quatro fluxos e o CODEOWNERS para `.github/`. O Eduardo integra.
4. Abrir um pedido de teste, ver as verificações rodarem e então criar a regra da `main` e o ambiente.
5. Tentar burlar: envio direto à `main`, aprovação pela conta dos agentes, commit depois da aprovação, merge com verificação vermelha. Tudo tem de ser recusado.
6. Só então definir o **marco**: Settings, Secrets and variables, Actions, Variables, `MARCO`, com o SHA completo do último commit da `main` que o Eduardo examinou. Registrar em `REVISOES.md` o SHA, a data e o motivo. O marco não serve para contornar recusa: mudá-lo depois exige novo registro.
7. Rodar a coleta à mão e conferir os pedidos.
8. Ligar o Pages.

## Como o Eduardo decide

- **`integridade` vermelha:** não aprovar. Não há exceção, nem por decisão.
- **Dado novo sem revisão:** ler o resumo e aprovar.
- **O IBGE mudou número já publicado:** ler o relatório em `registros/`. Para aceitar, a aprovação precisa conter as duas linhas que vêm prontas no pedido: o reconhecimento, com a identidade completa do manifesto, e o motivo, com pelo menos 15 letras. Sem elas, `decisao-do-titular` recusa. A própria revisão no GitHub, com data, autor e commit, é o registro.
- **Recusar:** fechar o pedido. Os mesmos dados da PAM não voltam sozinhos.

## Pedido de dados feito à mão

Qualquer pedido que mexa em `site/data`, em qualquer branch, precisa de manifesto. Depois de atualizar a branch com a `main`: `python automacao/manifesto.py manual "motivo da mudança"`.

## O que ainda não foi comprovado

Nada disto rodou no GitHub. Falta confirmar, no ensaio: se `decisao-do-titular` aparece como verificação do commit do pedido; se a verificação do robô roda após a autorização; os campos da API de execuções e trabalhos; e o comportamento do ambiente quando o Eduardo faz o merge e libera.
