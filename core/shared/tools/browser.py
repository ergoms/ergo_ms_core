"""Локальная сессия Chrome for Testing без Selenium Manager."""

from __future__ import annotations

from contextlib import contextmanager, ExitStack, suppress
import os
from pathlib import Path

from core.deployment.project_layout import package_dir
from ._local import ROOT, ToolError, _run, child_env, executable, operation, package_version, version, workspace

_PACKAGE = 'chrome-for-testing'
_FLAGS = {
    '--disable-dev-shm-usage', '--disable-gpu', '--mute-audio', '--no-sandbox', '--headless=new',
    '--disable-extensions', '--disable-component-extensions-with-background-pages', '--disable-background-networking',
    '--disable-sync', '--disable-translate', '--disable-default-apps', '--no-first-run', '--disable-remote-fonts',
    '--disable-features=Translate,MediaRouter,OptimizationHints', '--renderer-process-limit=2',
    '--disable-software-rasterizer', '--disable-javascript', '--no-proxy-server', '--window-size=1366,768',
    '--disable-blink-features=AutomationControlled',
}
_SETTINGS = ('--user-agent=', '--proxy-server=', '--proxy-bypass-list=', '--host-resolver-rules=')


def chrome_paths(root: Path | None = None) -> tuple[Path, Path]:
    directory = package_dir(root or ROOT, _PACKAGE)
    platform = 'win64' if os.name == 'nt' else 'linux64'
    suffix = '.exe' if os.name == 'nt' else ''

    def find(name: str) -> Path:
        return executable(directory, (f'{name}/{name}{suffix}', f'{name}-{platform}/{name}{suffix}'))

    return find('chrome'), find('chromedriver')


def installed_version() -> str:
    return package_version(_PACKAGE)


def _environment(work, chrome, root, proxy_env='inherit'):
    libraries = [chrome.parent]
    if os.name == 'posix':
        alsa = next(package_dir(root, 'alsa').rglob('libasound.so.2'), None)
        if alsa:
            libraries.append(alsa.parent)
    env = child_env(work, libraries)
    if proxy_env not in ('inherit', 'direct', 'explicit'):
        raise ToolError('invalid_input', 'Неизвестный режим сети браузера.')
    if proxy_env != 'inherit':
        for key in ('http_proxy', 'https_proxy', 'all_proxy'):
            env.pop(key, None)
            env.pop(key.upper(), None)
        if proxy_env == 'direct':
            env['NO_PROXY'] = '*'
    return env


def _windows_version(chrome: Path) -> str:
    # chrome.exe --version в Windows может открыть окно вместо печати версии.
    import ctypes

    api = ctypes.windll.version
    size = api.GetFileVersionInfoSizeW(str(chrome), None)
    buffer = ctypes.create_string_buffer(size)
    fixed = ctypes.POINTER(ctypes.c_uint32)()
    length = ctypes.c_uint()
    if (not size or not api.GetFileVersionInfoW(str(chrome), 0, size, buffer)
            or not api.VerQueryValueW(buffer, '\\', ctypes.byref(fixed), ctypes.byref(length))
            or length.value < 16 or fixed[0] != 0xFEEF04BD):
        raise ToolError('tool_incompatible', 'Не удалось прочитать версию Chrome.')
    return '.'.join(map(str, (fixed[2] >> 16, fixed[2] & 65535, fixed[3] >> 16, fixed[3] & 65535)))


def _check_pair(chrome, driver, work, env):
    browser = _windows_version(chrome) if os.name == 'nt' else version(
        _run([str(chrome), '--version'], work, env), 'Chrome',
    )
    driver_version = version(_run([str(driver), '--version'], work, env), 'ChromeDriver')
    if browser.split('.')[:3] != driver_version.split('.')[:3]:
        raise ToolError('tool_incompatible', 'Версии Chrome и ChromeDriver несовместимы.')
    return browser


def probe(root: Path | None = None) -> str:
    chrome, driver = chrome_paths(root)
    with workspace('chrome-check-', root) as work:
        return _check_pair(chrome, driver, work, _environment(work, chrome, root or ROOT))


def _options(source, chrome, profile):
    from selenium.webdriver import ChromeOptions

    options = ChromeOptions()
    if source is None:
        options.add_argument('--headless=new')
    else:
        if source.binary_location or source.debugger_address or source.extensions:
            raise ToolError('invalid_input', 'Браузер и профиль выбирает ядро.')
        options.page_load_strategy = source.page_load_strategy
        for arg in source.arguments:
            if arg not in _FLAGS and not arg.startswith(_SETTINGS):
                raise ToolError('invalid_input', 'Недопустимый параметр Chrome.')
            options.add_argument(arg)
        for key, value in source.experimental_options.items():
            if key not in ('prefs', 'excludeSwitches', 'useAutomationExtension'):
                raise ToolError('invalid_input', 'Недопустимый параметр Chrome.')
            if key == 'prefs' and not set(value) <= {
                'profile.managed_default_content_settings.images',
                'profile.managed_default_content_settings.javascript',
            }:
                raise ToolError('invalid_input', 'Недопустимая настройка профиля.')
            options.add_experimental_option(key, value)
    options.binary_location = str(chrome)
    options.add_argument(f'--user-data-dir={profile}')
    options.add_argument('--disable-component-update')
    if '--disable-background-networking' not in options.arguments:
        options.add_argument('--disable-background-networking')
    return options


def _start(chrome, driver, profile, env, source):
    from selenium.webdriver import Chrome
    from selenium.webdriver.chrome.service import Service

    class LocalService(Service):
        def env_path(self):
            # Selenium иначе отдаёт приоритет SE_CHROMEDRIVER перед executable_path.
            return str(driver)

    options = _options(source, chrome, profile)
    service = None
    try:
        service = LocalService(executable_path=str(driver), env=env)
        return Chrome(service=service, options=options)
    except Exception:
        if service is not None:
            with suppress(Exception):
                service.stop()
        raise ToolError('execution_failed', 'Не удалось открыть сессию Chrome.') from None


def _close(driver):
    try:
        driver.quit()
    except Exception:
        with suppress(Exception):
            driver.service.stop()


@contextmanager
def session(options=None, *, proxy_env='inherit', module='', job_id=''):
    with ExitStack() as stack:
        # Ошибки разбора страницы у потребителя не являются ошибками запуска браузера.
        with operation('browser.session', _PACKAGE, module, job_id) as fields:
            chrome, driver = chrome_paths()
            work = stack.enter_context(workspace('chrome-'))
            env = _environment(work, chrome, ROOT, proxy_env)
            fields['version'] = _check_pair(chrome, driver, work, env)
            instance = _start(chrome, driver, work / 'profile', env, options)
            stack.callback(_close, instance)
        yield instance
