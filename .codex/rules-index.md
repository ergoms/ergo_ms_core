<!-- Сгенерировано .codex/scripts/sync_codex_rules.py. Не редактировать. -->

# Оглавление правил Codex

Открывай исходные правила по ссылкам. Они доступны сразу после клонирования.
Обязательные правила собраны в [CODEX.md](CODEX.md).

## Общие правила

- [`.cursor/rules/api_code.mdc`](../.cursor/rules/api_code.mdc) — API ядра — BaseAPIView, BaseModelViewSet, Swagger, public_id, поиск пользователей (пути: `core/api/**/*.py, modules/*/api/**/*.py`)
- [`.cursor/rules/audit.mdc`](../.cursor/rules/audit.mdc) — Аудит действий — запись через мост, автоаудит CRUD, каталог действий, журнал отмен (undo.performed)
- [`.cursor/rules/celery-balance.mdc`](../.cursor/rules/celery-balance.mdc) — Балансировщик Celery — task_footprint.yaml, бюджет хоста, celery-balance, overlay
- [`.cursor/rules/celery-restart.mdc`](../.cursor/rules/celery-restart.mdc) — Задача модуля после перезапуска воркера или ergoms — task_restart.yaml, hold / drop / requeue, ergoms celery-parked --resume (пути: `modules/*/task_restart.yaml, core/api/src/core/utils/celery/restart_*.py`)
- [`.cursor/rules/celery.mdc`](../.cursor/rules/celery.mdc) — Celery — ergoms start-worker/beat, задачи в modules/, celery_config, логи
- [`.cursor/rules/chat-style.mdc`](../.cursor/rules/chat-style.mdc) — Тон ответов в чате — русский, полные фразы, без лишних англицизмов и телеграфа через тире и двоеточие (текст уже включён в CODEX.md)
- [`.cursor/rules/clarifying-questions.mdc`](../.cursor/rules/clarifying-questions.mdc) — Задавать уточняющие вопросы при неясных требованиях, а не додумывать (текст уже включён в CODEX.md)
- [`.cursor/rules/client-a11y.mdc`](../.cursor/rules/client-a11y.mdc) — Доступность и адаптив клиента — режимы UI, data-ergo-*, useUiModes, useBreakpoint, landmarks (пути: `core/client/**/*.vue, modules/*/client/**/*.vue, core/client/src/composables/useUiModes.js, core/client/src/composables/useBreakpoint.js`)
- [`.cursor/rules/client-perf.mdc`](../.cursor/rules/client-perf.mdc) — Производительность клиента Vue — lazy-чанки, async-модалки, параллельные API, prefetch меню
- [`.cursor/rules/client_code.mdc`](../.cursor/rules/client_code.mdc) — Клиент Vue — i18n ru/en, toast, confirm, импорты, компоненты ядра (пути: `core/client/**/*.vue, core/client/**/*.js, modules/*/client/**/*.vue, modules/*/client/**/*.js`)
- [`.cursor/rules/code.mdc`](../.cursor/rules/code.mdc) — Общие правила кода — размер файлов, SOLID, Celery, импорты, Swagger, комментарии (текст уже включён в CODEX.md)
- [`.cursor/rules/color-scheme.mdc`](../.cursor/rules/color-scheme.mdc) — Цветовая схема клиента — UI-токены, контраст и светлая/тёмная тема (пути: `core/client/**/*.vue, core/client/**/*.scss, core/client/**/*.css, modules/*/client/**/*.vue, modules/*/client/**/*.scss, modules/*/client/**/*.css`)
- [`.cursor/rules/components.mdc`](../.cursor/rules/components.mdc) — Индекс UI-компонентов ядра — SelectBox, SearchInput, DecimalInput, DatePicker, TimePicker, ToggleSwitch, TriStateSwitch, DropZone, FileCard, RemovableTags, FormCard, FormField, SettingsCard, SettingsCardRow, FilterMenu, DropDown, TextEditor, TabBar, StepRail, DataTable, UserAvatar, ImageHoverFrame, DocumentViewer, LinkBoard, GraphAtlas, LaneGraph
- [`.cursor/rules/console-output.mdc`](../.cursor/rules/console-output.mdc) — Метки консольного вывода ergoms — [OK]/[ERROR]/[WARNING]/[SKIP] на английском; текст через cli_locale.py и каталоги locales/ (пути: `**/cli_messages.yaml, **/cli_messages/**, **/console_tags.py, **/cli_locale.py, **/ergoms_console.py`)
- [`.cursor/rules/core-module-isolation.mdc`](../.cursor/rules/core-module-isolation.mdc) — Жёсткая изоляция ядра от домена модулей — запрет импортов modules/, имён модулей и доменных claim в ядре; только ModuleBridge и hook discovery (текст уже включён в CODEX.md)
- [`.cursor/rules/cursor-browser.mdc`](../.cursor/rules/cursor-browser.mdc) — Встроенный браузер Cursor, cursor-ide-browser, вход через #login из env/mcp.env, без пароля в чате
- [`.cursor/rules/data-table.mdc`](../.cursor/rules/data-table.mdc) — UI ядра — DataTable, раскрывающаяся подстрока и пагинация через enable-pagination
- [`.cursor/rules/database.mdc`](../.cursor/rules/database.mdc) — База данных — миграции Django, ORM, SqlAlchemyManager, DBConfig, ergoms
- [`.cursor/rules/dataset-search.mdc`](../.cursor/rules/dataset-search.mdc) — Поиск чужих датасетов и дампов — площадки, веб-корпуса, диски, курсы, статьи, соревнования, запросы и индексы URL
- [`.cursor/rules/date-picker.mdc`](../.cursor/rules/date-picker.mdc) — UI ядра — Дата — DatePicker
- [`.cursor/rules/decimal-input.mdc`](../.cursor/rules/decimal-input.mdc) — UI ядра — Ввод числа — DecimalInput
- [`.cursor/rules/deployment-infra.mdc`](../.cursor/rules/deployment-infra.mdc) — Redis, nginx, TLS, Docker — portable packages, ergoms install-*, redis_runtime, production за reverse proxy
- [`.cursor/rules/diagnose-before-code.mdc`](../.cursor/rules/diagnose-before-code.mdc) — Пустой экран, старый dist, nginx и CSP — сначала ergoms client-build и .env, потом правка кода
- [`.cursor/rules/django-migrations.mdc`](../.cursor/rules/django-migrations.mdc) — Django-миграции ERGO MS — читаемые имена индексов, нумерация, локальное сжатие schema, makemigrations, ergoms (пути: `**/migrations/*.py, **/models.py, **/models/**/*.py`)
- [`.cursor/rules/django.mdc`](../.cursor/rules/django.mdc) — Django и DRF в ERGO MS — PyPI-пакеты, ErgoUser (AbstractUser), admin отключён
- [`.cursor/rules/docker.mdc`](../.cursor/rules/docker.mdc) — Docker Compose ERGO MS — ergoms docker-*, DOCKER_*, compose profiles; при правках запуска/развёртывания учитывать Docker
- [`.cursor/rules/docs-prose.mdc`](../.cursor/rules/docs-prose.mdc) — Стиль документации для людей — .docs, README, термины сервер и клиент, без жаргона (пути: `.docs/**, **/README.md`)
- [`.cursor/rules/docs.mdc`](../.cursor/rules/docs.mdc) — Когда создавать документацию и схемы; стиль — writing-docs-and-rules.mdc; люди — .docs/ (текст уже включён в CODEX.md)
- [`.cursor/rules/document-viewer.mdc`](../.cursor/rules/document-viewer.mdc) — UI ядра — Просмотр PDF, DOCX и XLSX — DocumentViewer
- [`.cursor/rules/drop-down.mdc`](../.cursor/rules/drop-down.mdc) — UI ядра — Меню действий — DropDown
- [`.cursor/rules/drop-zone.mdc`](../.cursor/rules/drop-zone.mdc) — UI ядра — Зона файлов — DropZone
- [`.cursor/rules/env-examples.mdc`](../.cursor/rules/env-examples.mdc) — Шаблоны .env — корень + фрагменты env/*.example и databases.yaml (пути: `**/.env*.example, env/*.example, databases.yaml.example`)
- [`.cursor/rules/ergoms-clean.mdc`](../.cursor/rules/ergoms-clean.mdc) — ergoms clean — перед удалением virtual_env/packages останавливать nginx, redis, postgres (ergo_ms_* и процессы в packages) (пути: `core/deployment/**/clean.ps1, core/deployment/**/clean.sh`)
- [`.cursor/rules/ergoms-commands.mdc`](../.cursor/rules/ergoms-commands.mdc) — Техническая справка ergoms — commands.conf, help.manifest.yaml, help modules/module, префиксы api/npm
- [`.cursor/rules/ergoms-module-help.mdc`](../.cursor/rules/ergoms-module-help.mdc) — Справка ergoms для модулей — ergoms.help.yaml (ru source) + locales/<lang>/ergoms.help.yaml overlays (пути: `modules/**/ergoms.conf`)
- [`.cursor/rules/file-card.mdc`](../.cursor/rules/file-card.mdc) — UI ядра — Карточка файла — FileCard
- [`.cursor/rules/filter-menu.mdc`](../.cursor/rules/filter-menu.mdc) — Многоуровневая панель фильтров toolbar — FilterMenu из ядра (пути: `core/client/**/*.vue, core/client/**/*.js, modules/**/client/**/*.vue, modules/**/client/**/*.js`)
- [`.cursor/rules/form-card.mdc`](../.cursor/rules/form-card.mdc) — UI ядра — Формы — FormCard / FormField
- [`.cursor/rules/git-commits.mdc`](../.cursor/rules/git-commits.mdc) — Куда коммитить — обёртка ergo_ms против submodule core/api, core/client, core/media_api, modules; не пушить указатель SHA (текст уже включён в CODEX.md)
- [`.cursor/rules/github-org-community.mdc`](../.cursor/rules/github-org-community.mdc) — core/.github — submodule ergoms/.github, setup-full и update-submodules, синхронизация community-текстов с .docs при изменении системы (пути: `core/.github/**, .gitmodules`)
- [`.cursor/rules/gitignore.mdc`](../.cursor/rules/gitignore.mdc) — Какой .gitignore править — корень ergo_ms, сабмодули core/api, core/client, core/media_api, modules; отдельные репозитории (пути: `**/.gitignore`)
- [`.cursor/rules/global-admin.mdc`](../.cursor/rules/global-admin.mdc) — Глобальный админ — эквивалентность superuser и роли «Администратор»; единая проверка через PermissionService (пути: `**/adp/**, **/permissions.py, **/*permission*`)
- [`.cursor/rules/graph-atlas.mdc`](../.cursor/rules/graph-atlas.mdc) — UI ядра — Атлас — GraphAtlas
- [`.cursor/rules/host-lifecycle.mdc`](../.cursor/rules/host-lifecycle.mdc) — host_lifecycle.yaml — install/uninstall/stop модульных демонов в install-services и тестах без хардкода имён модулей
- [`.cursor/rules/huggingface-models.mdc`](../.cursor/rules/huggingface-models.mdc) — Снимки Hugging Face — huggingface_models.yaml, ergoms pull-huggingface-models (пути: `**/huggingface_models.yaml, core/deployment/huggingface/**, core/api/src/core/utils/huggingface_snapshot.py`)
- [`.cursor/rules/i18n.mdc`](../.cursor/rules/i18n.mdc) — Локализация UI и API — vue-i18n, Django gettext, package.nls расширений VS Code, язык профиля (пути: `core/client/src/i18n/**, **/locales.js, core/api/locale/**, core/api/src/config/settings/localization.py, .vscode/extensions/**/*.nls.json, .vscode/extensions/**/*.nls.*.json, **/locales/**/*.yaml`)
- [`.cursor/rules/icons.mdc`](../.cursor/rules/icons.mdc) — Lucide-иконки — канон PascalCase, LucideIcon в ядре, модули только строковые имена (пути: `core/client/src/components/LucideIcon.vue, core/client/src/components/LucideMotionIcon.vue, core/client/src/js/lucideIconLoader.js, core/client/src/js/lucideMotionIconLoader.js, core/client/src/js/lucideMotionIconGlob.js, core/client/src/config/icons-mapping.js, core/client/src/modules/icons/**, core/client/src/integrations/appsMenu.js, core/client/src/integrations/headerUserMenu.js, **/appsMenu.js, **/headerUserMenu.js, **/menu/migration_utils.py, **/*_menu*.py, **/userSettingsTabs.js`)
- [`.cursor/rules/image-hover-frame.mdc`](../.cursor/rules/image-hover-frame.mdc) — UI ядра — поставить, заменить или удалить обложку, аватар и другую картинку — ImageHoverFrame
- [`.cursor/rules/image-lightbox.mdc`](../.cursor/rules/image-lightbox.mdc) — UI ядра — ImageLightbox, предпросмотр фото, галерея и зум
- [`.cursor/rules/lane-graph.mdc`](../.cursor/rules/lane-graph.mdc) — UI ядра — Схема по колонкам — LaneGraph
- [`.cursor/rules/lifecycle-pipeline.mdc`](../.cursor/rules/lifecycle-pipeline.mdc) — Единый lifecycle-pipeline ergoms — runner.py, рецепты, шаги, internal_dispatch, VS Code tasks, Docker compose (пути: `core/deployment/lifecycle/**`)
- [`.cursor/rules/lifecycle-python-runtime.mdc`](../.cursor/rules/lifecycle-python-runtime.mdc) — lifecycle/runner.py — portable Python (bootstrap, без сторонних пакетов) vs venv Python (PyYAML, Poetry); запрет eager-import yaml/сторонних пакетов в цепочке setup-full; subprocess на venv вместо import в процессе runner (пути: `core/deployment/lifecycle/**, core/deployment/scripts/**, core/deployment/security/**, core/deployment/nginx/**, core/deployment/docker/**, core/deployment/config_scaffold/**`)
- [`.cursor/rules/link-board.mdc`](../.cursor/rules/link-board.mdc) — UI ядра — Схема связей — LinkBoard
- [`.cursor/rules/loading-content-area.mdc`](../.cursor/rules/loading-content-area.mdc) — Плавная загрузка списков и блоков контента — LoadingContentArea из ядра (пути: `core/client/**/*.vue, modules/**/client/**/*.vue`)
- [`.cursor/rules/log-error.mdc`](../.cursor/rules/log-error.mdc) — Логирование ошибок на клиенте — logError, logWarn, client-browser.log, без console.error(axios) (пути: `**/logError.js, core/client/src/js/utils/**`)
- [`.cursor/rules/logging.mdc`](../.cursor/rules/logging.mdc) — Логирование ERGO MS — logs/, logging_config, logError, Celery, env ERGO_LOG_*, ergoms logs, без FileHandler в коде
- [`.cursor/rules/long-running-jobs.mdc`](../.cursor/rules/long-running-jobs.mdc) — Долгий расчёт, обучение и обход каталога — Celery --async, чекпоинт и --resume, не shell Cursor
- [`.cursor/rules/mcp.mdc`](../.cursor/rules/mcp.mdc) — MCP серверы ERGO MS — модульный mcp/, registry, расширение module-mcp, отдельная строка в Cursor на модуль (пути: `modules/**/mcp/**, .cursor/mcp*.yaml, .cursor/mcp*.py`)
- [`.cursor/rules/media_api.mdc`](../.cursor/rules/media_api.mdc) — Файлы — только через media_api (пути: `core/media_api/**, core/api/src/core/utils/media_client/**, core/api/src/core/utils/media_signing.py, core/api/src/core/utils/media_views.py, core/api/src/core/utils/media_storage.py, core/api/src/core/utils/media_upload_quota.py, core/api/src/core/utils/media_upload_validation.py, core/shared/media_hmac.py, env/media.env*`)
- [`.cursor/rules/member-picker.mdc`](../.cursor/rules/member-picker.mdc) — UI ядра — Multi-select выбор пользователей — MemberPickerModal
- [`.cursor/rules/menu.mdc`](../.cursor/rules/menu.mdc) — Боковое меню — миграции MenuMigrationHelper, MenuItem в БД, MenuList, MenuPanel (пути: `core/client/src/components/menu/**, **/menu/migration_utils.py, **/*_menu*.py, **/menuService.js, **/MenuPanel.vue`)
- [`.cursor/rules/modal-center.mdc`](../.cursor/rules/modal-center.mdc) — Модальные окна — ModalCenter; подтверждения — confirm.js (пути: `core/client/**/*.vue, modules/**/client/**/*.vue`)
- [`.cursor/rules/modularization.mdc`](../.cursor/rules/modularization.mdc) — Вынос модуля в отдельный сервис — схемы PostgreSQL, JSON-мост, запрет межсхемных FK, монолит для разработки (пути: `modules/*/api/schema.yaml, modules/*/api/bridge_manifest.yaml, modules/*/api/models.py, core/api/src/core/integrations/**, core/api/src/core/utils/database/**`)
- [`.cursor/rules/module-behavior.mdc`](../.cursor/rules/module-behavior.mdc) — Пожелания из чата про модуль писать в BEHAVIOR.md; читать оглавление и только нужную тему из behavior/ (пути: `modules/**`)
- [`.cursor/rules/module-contracts-catalog.mdc`](../.cursor/rules/module-contracts-catalog.mdc) — Каталог имён platform-контрактов ModuleBridge — сервер, клиент, hook-файлы, пример session-scope
- [`.cursor/rules/module-contracts.mdc`](../.cursor/rules/module-contracts.mdc) — Platform-контракты ModuleBridge — каталог ядра только для контрактов, которые ядро потребляет; межмодульные группы без ядра (пути: `core/api/src/core/integrations/**, core/client/src/integrations/**, **/module_contracts.py, **/moduleContracts.js, **/integrations.py, **/integrations.js`)
- [`.cursor/rules/module-cursor-rules.mdc`](../.cursor/rules/module-cursor-rules.mdc) — Правила Cursor в modules/ — вложенные .cursor/rules и короткий AGENTS.md, без копии плагина
- [`.cursor/rules/module-docs.mdc`](../.cursor/rules/module-docs.mdc) — Документация модуля — AGENTS.md, BEHAVIOR.md, .cursor/rules, README; обновлять при смене контрактов, безопасности, CLI и hooks (пути: `modules/**/README.md, modules/**/AGENTS.md, modules/**/BEHAVIOR.md, modules/**/.cursor/rules/**, modules/**/ergoms.help.yaml, modules/**/ergoms.conf`)
- [`.cursor/rules/module-vscode-tasks.mdc`](../.cursor/rules/module-vscode-tasks.mdc) — vscode.tasks.yaml — модульные задачи Run Task и include_in для setup-full / start-all (пути: `**/vscode.tasks.yaml`)
- [`.cursor/rules/modules.mdc`](../.cursor/rules/modules.mdc) — Модули modules/ — структура, регистрация, ModuleBridge, theme-defaults.js, Celery, git-submodule (пути: `modules/*/api/apps.py, modules/*/api/integrations.py, modules/*/api/celery_config.py, modules/*/api/celery_beat_config.py, modules/*/api/permission_catalog.py, modules/*/api/schema.yaml, modules/*/api/bridge_manifest.yaml, modules/*/api/search_indexes.py, modules/*/client/js/routes.js, modules/*/client/js/integrations.js, modules/*/client/js/theme-defaults.js, modules/*/client/js/endpoints.js, modules/*/client/js/permission-rules.js, modules/*/client/js/routeGuard.js, modules/*/client/js/locales.js, modules/*/integrations.yaml, modules/*/process_roles.yaml, modules/*/host_lifecycle.yaml, modules/*/packages.yaml, modules/*/huggingface_models.yaml, modules/*/runtime_requirements.yaml, modules/*/model_providers.yaml, modules/*/vscode.tasks.yaml, modules/*/task_footprint.yaml, modules/*/task_restart.yaml`)
- [`.cursor/rules/nginx-spa-boot.mdc`](../.cursor/rules/nginx-spa-boot.mdc) — Клиент за nginx — пустой экран, пустая консоль, client-build, Login-маршруты, nginx-access.log (пути: `core/client/src/js/routers.js, core/client/src/config/routes.js, core/client/src/js/clientBootTrace.js, core/client/src/App.vue, core/deployment/nginx/**, core/deployment/docker/nginx/**`)
- [`.cursor/rules/no-auto-env-write.mdc`](../.cursor/rules/no-auto-env-write.mdc) — Запрет автозаписи в .env — значения по умолчанию в src.config.env и *_runtime; .env только вручную (пути: `**/env.py, **/*_runtime.py, core/deployment/**/*env*, **/.env.example`)
- [`.cursor/rules/no-direct-manage-py.mdc`](../.cursor/rules/no-direct-manage-py.mdc) — Команды проекта — только ergoms, не manage.py/pip/npm напрямую; одно окружение virtual_env/python (текст уже включён в CODEX.md)
- [`.cursor/rules/no-host-fingerprint.mdc`](../.cursor/rules/no-host-fingerprint.mdc) — Не фиксировать в репозитории железо хоста — RAM, CPU, GPU, диски, «на этом сервере» (текст уже включён в CODEX.md)
- [`.cursor/rules/notifications.mdc`](../.cursor/rules/notifications.mdc) — Уведомления — создание и отзыв через мост, каталог событий
- [`.cursor/rules/npm-workspace.mdc`](../.cursor/rules/npm-workspace.mdc) — npm workspace в virtual_env/npm — package.json, lock, node_modules, ergoms npm, Vite resolve, Docker; без symlink на корневой node_modules (пути: `package.json, virtual_env/npm/**, core/client/package.json, core/client/vite.config.js, modules/*/client/package.json, core/deployment/**/*npm*, core/deployment/scripts/start_client_if_*.py, core/deployment/project_layout.py`)
- [`.cursor/rules/oc.mdc`](../.cursor/rules/oc.mdc) — Кроссплатформенность Windows и Linux — os_abstraction, process-ops, ergoms win:/linux: (пути: `core/deployment/windows/**, core/deployment/linux/**, **/os_abstraction/**, **/process-ops.js`)
- [`.cursor/rules/packages.mdc`](../.cursor/rules/packages.mdc) — Portable-пакеты virtual_env/packages — реестр ядра, packages.yaml модулей, ergoms package-*
- [`.cursor/rules/pagination.mdc`](../.cursor/rules/pagination.mdc) — Пагинация списков в клиенте — Pagination / DataTable, не bootstrap ul.pagination (пути: `**/Pagination*.vue, **/DataTable.vue, **/useRouteQueryState.js`)
- [`.cursor/rules/parser-pages.mdc`](../.cursor/rules/parser-pages.mdc) — Парсер хранит полный HTML страницы в media через store_parsed_page, каталог pages
- [`.cursor/rules/permission_rules.mdc`](../.cursor/rules/permission_rules.mdc) — Проверка прав на маршрутах клиента — permission-rules.js, только UX (пути: `**/permission-rules.js, **/permission-sections.js, core/client/src/modules/permissions/**`)
- [`.cursor/rules/person.mdc`](../.cursor/rules/person.mdc) — Карточка человека Person в ядре — личность без учётки, user_public_id, person_public_id, снимок ФИО, однофамильцы, слияние, CORE_PERSON_*
- [`.cursor/rules/postgres-portable.mdc`](../.cursor/rules/postgres-portable.mdc) — Portable PostgreSQL — virtual_env/packages/postgres, env/postgres.env, databases.yaml host/port, службы из POSTGRES_SERVICE_* (пути: `**/install_postgres.py, **/postgres_common.py, **/postgres_steps.py, **/postgres.ps1, **/postgres.sh, env/postgres.env*, core/deployment/**/core.ps1, core/deployment/**/core.sh`)
- [`.cursor/rules/process-roles.mdc`](../.cursor/rules/process-roles.mdc) — process_roles.yaml — учёт модульных процессов в ergoms resource-usage через ModuleCatalog
- [`.cursor/rules/project-root-artifacts-details.mdc`](../.cursor/rules/project-root-artifacts-details.mdc) — Детали хранения артефактов в ERGO_ROOT — virtual_env, certbot, кэши, temp, Docker (пути: `core/deployment/**`)
- [`.cursor/rules/project-root-artifacts.mdc`](../.cursor/rules/project-root-artifacts.mdc) — Артефакты runtime только в ERGO_ROOT; вне корня — только регистрация служб ОС (пути: `core/deployment/**, virtual_env/**`)
- [`.cursor/rules/ps1-encoding.mdc`](../.cursor/rules/ps1-encoding.mdc) — PowerShell .ps1 в deployment — UTF-8 BOM при кириллице, ps1_io.write_ps1, ps1-encoding-check (пути: `core/deployment/**/*.ps1`)
- [`.cursor/rules/realtime.mdc`](../.cursor/rules/realtime.mdc) — Realtime — WebSocket, SSE, http_polling, RealtimeHub, JWT auth, REALTIME_TRANSPORT (пути: `**/ws/**, **/realtime/**, **/consumers/**, **/routing.py, **/asgi.py`)
- [`.cursor/rules/removable-tags.mdc`](../.cursor/rules/removable-tags.mdc) — UI ядра — Список снимаемых меток — RemovableTags
- [`.cursor/rules/route-concealment.mdc`](../.cursor/rules/route-concealment.mdc) — Эмуляция 404 — meta.notFoundIfDenied, тот же экран что у несуществующего адреса (пути: `**/client/js/routes.js, core/client/src/config/routes.js, core/client/src/js/routers.js, core/client/src/js/routeConcealment.js, core/client/src/LayoutMenu.vue`)
- [`.cursor/rules/route-guards.mdc`](../.cursor/rules/route-guards.mdc) — Route guards клиента — routeGuard.js, авто-discovery, порядок в beforeEach (пути: `**/routeGuard.js, core/client/src/modules/routing/**, core/client/src/js/session/**`)
- [`.cursor/rules/sandbox-copy.mdc`](../.cursor/rules/sandbox-copy.mdc) — Песочницы модулей — сценарии и связный текст фикстур не переводить на en/fr, пока разработчик сам не попросил (пути: `modules/**/Sandbox/**, modules/**/sandbox/**`)
- [`.cursor/rules/search-input.mdc`](../.cursor/rules/search-input.mdc) — Поля текстового поиска на клиенте — только SearchInput из ядра (пути: `core/client/**/*.vue, core/client/**/*.js, modules/**/client/**/*.vue, modules/**/client/**/*.js`)
- [`.cursor/rules/search.mdc`](../.cursor/rules/search.mdc) — Централизованный поиск ERGO MS — Meilisearch BM25, core.search, useListSearch, search_indexes.py
- [`.cursor/rules/security-details.mdc`](../.cursor/rules/security-details.mdc) — Безопасность ERGO MS подробно — .env, auth, public_id, localStorage, cookies, WebSocket, media_api, инъекции, логи; примеры BAD/GOOD
- [`.cursor/rules/security.mdc`](../.cursor/rules/security.mdc) — Стандарты безопасности ERGO MS — конфиденциальные данные, auth, public_id, storage, чеклист; детали в security-details.mdc (текст уже включён в CODEX.md)
- [`.cursor/rules/select-box.mdc`](../.cursor/rules/select-box.mdc) — Выпадающие списки на клиенте — только SelectBox из ядра (пути: `core/client/**/*.vue, core/client/**/*.js, modules/**/client/**/*.vue, modules/**/client/**/*.js`)
- [`.cursor/rules/settings-card.mdc`](../.cursor/rules/settings-card.mdc) — UI ядра — Настройки — SettingsCard / SettingsCardRow
- [`.cursor/rules/sh-encoding.mdc`](../.cursor/rules/sh-encoding.mdc) — Shell .sh в deployment — только LF без BOM, sh_io.write_sh, sh-encoding-check (пути: `core/deployment/**/*.sh`)
- [`.cursor/rules/source-monitor.mdc`](../.cursor/rules/source-monitor.mdc) — Мониторинг фоновых источников — source_monitor, claim/attach, снимок без сборки в GET, useSourceMonitor (пути: `**/monitor/**, **/source_monitor/**, **/useSourceMonitor.js, **/SourceRunActions.vue, **/LiveRateChart.vue`)
- [`.cursor/rules/status-reports.mdc`](../.cursor/rules/status-reports.mdc) — Ответ «как процесс», «сколько осталось», «идёт», «есть капча» — только факты и числа
- [`.cursor/rules/step-rail.mdc`](../.cursor/rules/step-rail.mdc) — UI ядра — Шкала шагов — StepRail
- [`.cursor/rules/struct.mdc`](../.cursor/rules/struct.mdc) — Архитектура ERGO MS — ядро core/, модули modules/, discovery, ModuleBridge, сервер и клиент (текст уже включён в CODEX.md)
- [`.cursor/rules/system-test.mdc`](../.cursor/rules/system-test.mdc) — Системные тесты ERGO MS — ergoms system-test, изоляция с нуля, Docker, worktree, службы ОС, Playwright (пути: `core/deployment/**, core/client/e2e/**`)
- [`.cursor/rules/tab-bar.mdc`](../.cursor/rules/tab-bar.mdc) — UI ядра — Вкладки — TabBar
- [`.cursor/rules/testing.mdc`](../.cursor/rules/testing.mdc) — Изолированные тесты модулей и системный контур — ergoms api test, ergoms system-test
- [`.cursor/rules/text-editor.mdc`](../.cursor/rules/text-editor.mdc) — UI ядра — Текст — TextEditor
- [`.cursor/rules/themes.mdc`](../.cursor/rules/themes.mdc) — Темы оформления — глобальные и модульные, theme-defaults.js, ModuleThemeScope, UI-токены, шрифты (пути: `**/theme-defaults.js, **/theme-bootstrap.scss, core/client/src/modules/themes/**, core/client/src/scss/**, **/*Theme*.vue, **/*ThemeScope*`)
- [`.cursor/rules/time-picker.mdc`](../.cursor/rules/time-picker.mdc) — UI ядра — Время — TimePicker
- [`.cursor/rules/time-utils.mdc`](../.cursor/rules/time-utils.mdc) — Даты и время на клиенте — timeUtils.js, getRelativeTime, formatDateTime
- [`.cursor/rules/toast-undo.mdc`](../.cursor/rules/toast-undo.mdc) — Отмена через success-toast — showUndoableSuccess, undoRegistry, CLIENT_TOAST_UNDO_ENABLED, undoAudit
- [`.cursor/rules/toggle-switch.mdc`](../.cursor/rules/toggle-switch.mdc) — UI ядра — Тумблер — ToggleSwitch
- [`.cursor/rules/tri-state-switch.mdc`](../.cursor/rules/tri-state-switch.mdc) — UI ядра — Трёхпозиционный тумблер — TriStateSwitch
- [`.cursor/rules/ui-screenshots.mdc`](../.cursor/rules/ui-screenshots.mdc) — Снимки интерфейса — кадр 1920×1080, осмысленные части страницы, Roboto, заполненная разобранная карточка, архив в virtual_env/cache/ui-screenshots
- [`.cursor/rules/user-avatar.mdc`](../.cursor/rules/user-avatar.mdc) — UI ядра — Аватар пользователя — UserAvatar
- [`.cursor/rules/user-birth-date.mdc`](../.cursor/rules/user-birth-date.mdc) — Дата рождения и возраст пользователя — UserProfile.birth_date, без своего поля и ввода в модуле (пути: `modules/**`)
- [`.cursor/rules/user_search.mdc`](../.cursor/rules/user_search.mdc) — Поиск пользователей в API — facade над core.search; см. search.mdc
- [`.cursor/rules/virtual-env.mdc`](../.cursor/rules/virtual-env.mdc) — Виртуальное окружение Python — portable runtime, virtual_env/python, флаги PORTABLE_PYTHON_ENABLED
- [`.cursor/rules/vscode-extensions.mdc`](../.cursor/rules/vscode-extensions.mdc) — Расширения VS Code / Cursor в .vscode/extensions — версия, VSIX и установка (пути: `.vscode/extensions/**, .vscode/lib/**, .vscode/scripts/**`)
- [`.cursor/rules/vscode-tasks.mdc`](../.cursor/rules/vscode-tasks.mdc) — VS Code tasks.json ядра — ergoms, PATH, detail по-русски, hide, multi-terminal (пути: `**/.vscode/tasks.json`)
- [`.cursor/rules/word_docs.mdc`](../.cursor/rules/word_docs.mdc) — Создание и изменение Word-документов и экспорта в DOCX — метрические единицы (мм, см, pt), не дюймы (пути: `**/*.docx, **/word.py, **/word_*.py, **/*_docx.py, modules/*/api/summary_report.py`)
- [`.cursor/rules/writing-docs-and-rules.mdc`](../.cursor/rules/writing-docs-and-rules.mdc) — Как писать правила Cursor — frontmatter, alwaysApply, лимиты размера, .cursorrules для commit message (пути: `.cursor/rules/**, modules/*/.cursor/rules/**`)

## Правила модулей

В каталоге затронутого модуля открой `AGENTS.md` и применимые файлы `.cursor/rules/*.mdc`.
Они хранятся в репозитории модуля. После клонирования инициализируй подмодули.

## Локальные правила

Правила `*.local.mdc` лежат в рабочей копии. Хук собирает их оглавление вместе с правилами установленных модулей в `.codex/rules/rules-index.md`.
