---
description: Valida testes, segurança e release.yml, atualiza versão semântica, faz push com tag e acompanha o build no GitHub Actions
---

# Workflow `/deploy` — EZ Transcript

Execute este fluxo passo a passo. **Pare imediatamente** se qualquer verificação de teste ou segurança falhar.

## 1. Rodar suíte de testes automatizados
1. Execute os testes no ambiente virtual do projeto:
   ```bash
   .venv/bin/pytest -v
   ```
   *(Se `.venv` não existir, use `pytest -v`)*
2. Confirme que **100% dos testes passaram**. Se houver falhas, corrija antes de prosseguir.

## 2. Auditoria de Segurança e Privacidade
1. Verifique se nenhum arquivo de configuração pessoal está rastreado no Git:
   ```bash
   git ls-files | grep -E "ez_transcript_config\.json|\.env" || echo "OK: sem arquivos secretos rastreados"
   ```
2. Varra o repositório e o `git diff` em busca de chaves, tokens ou caminhos pessoais:
   ```bash
   git grep -n -E "(gsk_[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]+|sk-[A-Za-z0-9]{10,}|AIza[A-Za-z0-9_-]+|/Users/|C:\\\\Users\\\\)" || echo "CLEAN"
   git diff | grep -E "(\+.*(gsk_[A-Za-z0-9]{8,}|ghp_|sk-[A-Za-z0-9]{10,}|/Users/|C:\\\\Users\\\\))" || echo "DIFF_CLEAN"
   ```
3. Se qualquer ocorrência real for encontrada, **aborte** e remova antes de commitar.

## 3. Verificar integridade do `.github/workflows/release.yml`
1. Leia `.github/workflows/release.yml` e confirme que contém:
   - Trigger em `push.tags: ['v*']`
   - Job `build-macos` gerando e enviando o artefato `EZ_Transcript_macOS.zip`
   - Job `build-windows` gerando e enviando o artefato `EZ_Transcript_Windows.zip`
   - Job `publish-release` com `needs: [build-macos, build-windows]` usando `softprops/action-gh-release@v2` para anexar `release-assets/*.zip`.

## 4. Confirmar nova versão semântica e publicar tag
1. Leia a versão atual em `ez_transcript.py` (`VERSION = "..."`) e a última tag Git:
   ```bash
   git describe --tags --abbrev=0 2>/dev/null || echo "sem tags"
   ```
2. **Pergunte e confirme com o usuário** qual deve ser a próxima versão semântica (ex.: `v1.0.1` ou `v1.1.0`) antes de alterar arquivos ou enviar para o GitHub.
3. Após confirmação do usuário:
   - Atualize `VERSION = "<X.Y.Z>"` em `ez_transcript.py` (sem o prefixo `v`).
   - Re-execute `.venv/bin/pytest -v` para garantir que nada quebrou.
   - Faça commit e crie a tag anotada:
     ```bash
     git add ez_transcript.py tests/ .agent/workflows/deploy.md .gitignore
     git status
     git commit -m "release: v<X.Y.Z>"
     git tag -a "v<X.Y.Z>" -m "Release v<X.Y.Z>"
     git push origin main --tags
     ```

## 5. Acompanhar GitHub Actions e retornar link do Release
1. Se o CLI `gh` estiver instalado e autenticado (`gh auth status`):
   ```bash
   gh run list --limit 3
   gh run watch --exit-status
   gh release view "v<X.Y.Z>" --json url,assets --jq '{url: .url, assets: [.assets[].name]}'
   ```
2. Caso `gh` não esteja disponível, consulte a URL de Actions/Releases do repositório (`https://github.com/alannzito-source/ez-transcript/actions` e `https://github.com/alannzito-source/ez-transcript/releases/tag/v<X.Y.Z>`) e informe o usuário.
3. Só considere o deploy finalizado após confirmar que o Release publicado contém **`EZ_Transcript_macOS.zip`** e **`EZ_Transcript_Windows.zip`**, devolvendo o link direto ao usuário.
