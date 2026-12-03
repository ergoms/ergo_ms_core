# ergo_ms — инструкции для Codex

Правила из `.cursor/rules` лежат в `.Codex/rules/` и собираются автоматически. Для alwaysApply-правил копии без `paths` грузятся в каждой сессии, остальные — при работе с подходящими файлами.

Правила модулей `modules/<имя>/.cursor/rules/*.mdc` копируются в `.Codex/rules/modules/<имя>/` и грузятся по `globs` модуля. Этот каталог не в git: его пересобирает хук SessionStart из `.Codex/settings.json`. Вложенный `modules/<имя>/.Codex/rules/` Codex не читает, туда правила не клади.

Правила без `globs` и `alwaysApply` Cursor подключает по описанию. Для них есть оглавления: `.Codex/rules/rules-index.md` (ядро), `.Codex/rules/modules/rules-index.md` (модули) и `.Codex/rules/local/rules-index.md` (личные `*.local.mdc` этого сервера, не в git). Если задача совпадает с описанием в оглавлении, сначала открой это правило, потом действуй. Доступ к узлам кластера, SSH и VPN описаны в локальных правилах.

Менять правила нужно в `.cursor/rules` (корня или модуля), копии не редактировать. После правок запустить `python3 .Codex/scripts/sync_claude_rules.py`.
