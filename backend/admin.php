<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();

header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');
header('Referrer-Policy: no-referrer');
header('Cache-Control: no-store, max-age=0');
header('X-Robots-Tag: noindex, nofollow');

if (session_status() !== PHP_SESSION_ACTIVE) {
    $siteUrl = (string) ($config['newsletter']['site_url'] ?? '');
    $secureCookie = stacklight_is_https() || str_starts_with($siteUrl, 'https://');
    session_name('stacklight_admin');
    session_set_cookie_params([
        'lifetime' => 0,
        'path' => '/api/',
        'secure' => $secureCookie,
        'httponly' => true,
        'samesite' => 'Strict',
    ]);
    ini_set('session.use_strict_mode', '1');
    ini_set('session.use_only_cookies', '1');
    session_start();
}

function h($value): string
{
    return stacklight_h($value);
}

function admin_url(string $view, array $params = []): string
{
    $params = array_merge(['view' => $view], $params);
    return 'admin.php?' . http_build_query($params);
}

function admin_csrf(): string
{
    if (empty($_SESSION['csrf']) || !is_string($_SESSION['csrf'])) {
        $_SESSION['csrf'] = bin2hex(random_bytes(32));
    }
    return $_SESSION['csrf'];
}

function admin_check_csrf(): void
{
    $sent = $_POST['csrf'] ?? '';
    if (!is_string($sent) || $sent === '' || !hash_equals(admin_csrf(), $sent)) {
        http_response_code(403);
        exit('CSRF check failed');
    }
}

function admin_page(string $title, string $body, int $status = 200): void
{
    http_response_code($status);
    header('Content-Type: text/html; charset=utf-8');
    header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'");
    $csrf = h(admin_csrf());
    echo '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1">'
        . '<meta name="robots" content="noindex,nofollow">'
        . '<title>' . h($title) . ' — Stacklight</title><style>'
        . ':root{--ink:#1c1b19;--muted:#5f5b51;--paper:#f2ede2;--card:#faf6ec;--line:#d4ccbc;--accent:#c23a16;--ok:#3f6b40}'
        . '*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,sans-serif}'
        . 'a{color:var(--accent)}header{display:flex;gap:16px;align-items:center;justify-content:space-between;padding:16px 24px;border-bottom:1px solid var(--line);background:var(--card);flex-wrap:wrap}'
        . 'header strong{font-size:18px}nav a{margin-right:14px;text-decoration:none;color:var(--ink)}nav a.active{color:var(--accent);font-weight:600}'
        . 'nav .nav-export{display:inline;margin-right:14px}nav .nav-export button{border:0;background:none;padding:0;color:var(--accent);font:inherit;cursor:pointer}'
        . 'main{max-width:1200px;margin:0 auto;padding:24px}'
        . '.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:24px}'
        . '.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}.card b{display:block;font-size:28px}.card span{color:var(--muted)}'
        . 'table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);font-size:14px}'
        . '.table-scroll{overflow-x:auto}'
        . 'th,td{text-align:left;vertical-align:top;padding:10px;border-bottom:1px solid var(--line)}th{background:#efe7d7;white-space:nowrap}'
        . 'td.message{white-space:pre-wrap;max-width:460px;overflow-wrap:anywhere}'
        . '.muted{color:var(--muted);font-size:12px}.status{display:inline-block;padding:2px 8px;border-radius:999px;background:#e5ddc9;font-size:12px}'
        . '.status.new{background:#f4c9bb;color:#7a2410}.status.done{background:#cfe2cf;color:#234d24}.status.spam{background:#ddd;color:#555}'
        . '.actions{display:flex;gap:6px;flex-wrap:wrap;margin-top:8px}.actions button,.login button,.logout button{cursor:pointer;border:1px solid var(--line);background:#fff;border-radius:6px;padding:5px 9px;font:inherit;font-size:12px}'
        . '.actions button:hover,.login button:hover{background:#f1e9d9}'
        . '.login{max-width:420px;margin:10vh auto;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:24px}'
        . '.login label{display:block;margin:14px 0 6px;font-weight:600}.login input{width:100%;padding:10px;border:1px solid var(--line);border-radius:6px;font:inherit}'
        . '.login button{margin-top:16px;width:100%;padding:10px;background:var(--accent);color:#fff;border-color:var(--accent);font-weight:600}'
        . '.notice{padding:10px 14px;border-radius:8px;background:#e3efdf;margin-bottom:18px}.notice.error{background:#f6d7cf}'
        . '.empty{padding:24px;background:var(--card);border:1px dashed var(--line);border-radius:10px}'
        . '.panel{max-width:780px;background:var(--card);border:1px solid var(--line);border-radius:10px;padding:20px;margin-bottom:18px}'
        . '.panel h2{margin:0 0 12px;font-size:20px}.panel li{margin:4px 0}'
        . '.secret{display:inline-block;font-family:ui-monospace,Consolas,monospace;font-size:18px;letter-spacing:.08em;background:#efe7d7;padding:8px 10px;border-radius:6px;word-break:break-all}'
        . '.codes{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:8px;margin:12px 0 18px;font-family:ui-monospace,Consolas,monospace}'
        . '.codes code{background:#efe7d7;padding:8px 10px;border-radius:6px;text-align:center}'
        . '.inline-form{display:flex;gap:8px;align-items:flex-end;flex-wrap:wrap;margin:14px 0;padding-top:14px;border-top:1px solid var(--line)}'
        . '.inline-form label{flex:1 1 220px;font-weight:600}.inline-form input{flex:0 1 160px;padding:8px;border:1px solid var(--line);border-radius:6px;font:inherit}'
        . '.inline-form button{cursor:pointer;border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:6px;padding:9px 12px;font:inherit;font-weight:600}'
        . '.status.pending{background:#f4e3b8;color:#6b4d08}.status.subscribed{background:#cfe2cf;color:#234d24}.status.unsubscribed{background:#ddd;color:#555}'
        . '</style></head><body>' . $body . '</body></html>';
}

$configured = trim((string) $config['admin_token']);

if ($configured === '') {
    admin_page(
        'Пароль не задан',
        '<main><div class="login"><h1>Пароль не задан</h1>'
        . '<p>Создайте <code>api/config.php</code> или <code>stacklight-config.php</code> вне сайта и задайте <code>admin_token</code> случайной строкой длиной не менее 24 символов.</p>'
        . '<p class="muted">Образец конфигурации находится в <code>backend/config.example.php</code> в репозитории.</p>'
        . '</div></main>',
        503
    );
    exit;
}

try {
    $db = stacklight_db();
    $totpSecret = stacklight_totp_secret_get($db);
} catch (Throwable $e) {
    error_log('Stacklight admin setup error: ' . $e->getMessage());
    admin_page(
        'Вход недоступен',
        '<main><div class="login"><h1>Вход недоступен</h1><p>Проверьте журнал PHP, доступ к базе и настройки шифрования 2FA.</p></div></main>',
        503
    );
    exit;
}

$loggedIn = !empty($_SESSION['admin']);
$error = '';

if ($loggedIn) {
    $lastSeen = (int) ($_SESSION['last_seen'] ?? time());
    if ($lastSeen > 0 && time() - $lastSeen > 7200) {
        $_SESSION = [];
        session_regenerate_id(true);
        $loggedIn = false;
        $error = 'Сессия истекла. Войдите снова.';
    } else {
        $_SESSION['last_seen'] = time();
    }
}

if (!$loggedIn && !empty($_SESSION['admin_2fa_pending'])) {
    $started = (int) ($_SESSION['admin_2fa_started'] ?? 0);
    if ($started === 0 || time() - $started > 900) {
        $_SESSION['admin_2fa_pending'] = false;
        unset($_SESSION['admin_2fa_started']);
        $error = 'Время на ввод кода истекло. Войдите снова.';
    }
}

if (
    !$loggedIn
    && ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'
    && ($_POST['action'] ?? '') === 'login'
) {
    admin_check_csrf();
    $ipHash = stacklight_ip_hash(stacklight_client_ip());
    [$limit, $window] = stacklight_limit($config, 'admin_login');
    $retry = stacklight_rate_limit($db, 'admin_login', $ipHash, $limit, $window);
    if ($retry > 0) {
        $error = 'Слишком много попыток. Повторите через ' . max(1, (int) ceil($retry / 60)) . ' мин.';
    } else {
        $token = (string) ($_POST['token'] ?? '');
        $matches = $configured !== '' && str_starts_with($configured, '$')
            ? password_verify($token, $configured)
            : hash_equals($configured, $token);
        if ($matches) {
            session_regenerate_id(true);
            $_SESSION['csrf'] = bin2hex(random_bytes(32));
            $_SESSION['admin_2fa_pending'] = false;
            if ($totpSecret !== '') {
                $_SESSION['admin_2fa_pending'] = true;
                $_SESSION['admin_2fa_started'] = time();
            } else {
                $_SESSION['admin'] = true;
                $_SESSION['last_seen'] = time();
            }
            header('Location: admin.php');
            exit;
        }
        $error = 'Неверный пароль.';
    }
}

if (
    !$loggedIn
    && !empty($_SESSION['admin_2fa_pending'])
    && ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'
    && ($_POST['action'] ?? '') === 'verify_2fa'
) {
    admin_check_csrf();
    [$limit, $window] = stacklight_limit($config, 'admin_2fa');
    $retry = stacklight_rate_limit(
        $db,
        'admin_2fa',
        stacklight_ip_hash(stacklight_client_ip()),
        $limit,
        $window
    );
    if ($retry > 0) {
        $error = 'Слишком много попыток. Повторите через ' . max(1, (int) ceil($retry / 60)) . ' мин.';
    } else {
        $code = trim((string) ($_POST['code'] ?? ''));
        $ok = stacklight_write_transaction($db, static fn (): bool => stacklight_consume_admin_code($db, $code));
        if ($ok) {
            session_regenerate_id(true);
            $_SESSION['admin'] = true;
            $_SESSION['admin_2fa_pending'] = false;
            unset($_SESSION['admin_2fa_started']);
            $_SESSION['last_seen'] = time();
            $_SESSION['csrf'] = bin2hex(random_bytes(32));
            header('Location: admin.php');
            exit;
        }
        $error = 'Неверный код. Проверьте время на телефоне и попробуйте снова.';
    }
}

if (
    !$loggedIn
    && !empty($_SESSION['admin_2fa_pending'])
    && ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'
    && ($_POST['action'] ?? '') === 'cancel_2fa'
) {
    admin_check_csrf();
    $_SESSION['admin_2fa_pending'] = false;
    unset($_SESSION['admin_2fa_started']);
    header('Location: admin.php');
    exit;
}

if (!$loggedIn) {
    if (!empty($_SESSION['admin_2fa_pending'])) {
        $body = '<main><div class="login"><h1>Два фактора</h1>'
            . '<p>Введите шестизначный код из приложения-аутентификатора или один из резервных кодов.</p>'
            . ($error !== '' ? '<div class="notice error">' . h($error) . '</div>' : '')
            . '<form method="post" action="admin.php"><input type="hidden" name="action" value="verify_2fa">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<label for="code">Код</label><input id="code" name="code" type="text" inputmode="numeric" autocomplete="one-time-code" autofocus required>'
            . '<button type="submit">Подтвердить</button></form>'
            . '<form method="post" action="admin.php" style="margin-top:10px"><input type="hidden" name="action" value="cancel_2fa">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<button type="submit" style="background:#fff;color:#1c1b19">Начать заново</button></form>'
            . '<p class="muted">Если телефон потерян, используйте резервный код или сбросьте 2FA через CLI.</p></div></main>';
        admin_page('Два фактора', $body, $error !== '' ? 401 : 200);
        exit;
    }
    $body = '<main><div class="login"><h1>Stacklight</h1><p>Вход в панель заявок, сообщений и подписчиков.</p>'
        . ($error !== '' ? '<div class="notice error">' . h($error) . '</div>' : '')
        . '<form method="post" action="admin.php"><input type="hidden" name="action" value="login">'
        . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
        . '<label for="token">Пароль администратора</label><input id="token" name="token" type="password" autocomplete="current-password" required>'
        . '<button type="submit">Войти</button></form>'
        . '<p class="muted">Доступ только по HTTPS. Кука сессии HttpOnly, SameSite=Strict. Сессия истекает через 2 часа бездействия.</p></div></main>';
    admin_page('Вход', $body, $error !== '' ? 401 : 200);
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'logout') {
    admin_check_csrf();
    $_SESSION = [];
    if (ini_get('session.use_cookies')) {
        $params = session_get_cookie_params();
        setcookie(session_name(), '', time() - 42000, $params['path'], $params['domain'] ?? '', (bool) $params['secure'], (bool) $params['httponly']);
    }
    session_destroy();
    header('Location: admin.php');
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'enable_2fa') {
    admin_check_csrf();
    $candidate = (string) ($_SESSION['totp_candidate'] ?? '');
    $code = trim((string) ($_POST['code'] ?? ''));
    $counter = $candidate === '' ? null : stacklight_totp_counter($candidate, $code);
    if ($counter === null) {
        $_SESSION['flash'] = 'Код не подошёл. Проверьте время на телефоне и попробуйте снова.';
        $_SESSION['flash_error'] = true;
        header('Location: ' . admin_url('security'));
        exit;
    }
    $codes = stacklight_recovery_codes();
    $hashes = json_encode(stacklight_recovery_hashes($codes), JSON_THROW_ON_ERROR);
    $enabled = stacklight_write_transaction($db, static function () use ($db, $candidate, $counter, $hashes): bool {
        if (stacklight_totp_secret_get($db) !== '') {
            return false;
        }
        stacklight_totp_secret_set($db, $candidate);
        stacklight_setting_set($db, 'admin_totp_last_counter', (string) $counter);
        stacklight_setting_set($db, 'admin_recovery_hashes', $hashes);
        return true;
    });
    unset($_SESSION['totp_candidate']);
    if ($enabled) {
        $_SESSION['recovery_codes'] = $codes;
        $_SESSION['flash'] = 'Двухфакторная аутентификация включена. Сохраните резервные коды.';
    } else {
        $_SESSION['flash'] = 'Двухфакторная аутентификация уже включена.';
        $_SESSION['flash_error'] = true;
    }
    header('Location: ' . admin_url('security'));
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'disable_2fa') {
    admin_check_csrf();
    $code = trim((string) ($_POST['code'] ?? ''));
    $disabled = stacklight_write_transaction($db, static function () use ($db, $code): bool {
        if (!stacklight_consume_admin_code($db, $code)) {
            return false;
        }
        stacklight_clear_admin_2fa($db);
        return true;
    });
    if (!$disabled) {
        $_SESSION['flash'] = 'Чтобы отключить 2FA, введите текущий код.';
        $_SESSION['flash_error'] = true;
        header('Location: ' . admin_url('security'));
        exit;
    }
    $_SESSION['flash'] = 'Двухфакторная аутентификация отключена.';
    header('Location: ' . admin_url('security'));
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'new_recovery') {
    admin_check_csrf();
    $code = trim((string) ($_POST['code'] ?? ''));
    $codes = stacklight_write_transaction($db, static function () use ($db, $code): array {
        if (!stacklight_consume_admin_code($db, $code, false)) {
            return [];
        }
        $codes = stacklight_recovery_codes();
        stacklight_setting_set(
            $db,
            'admin_recovery_hashes',
            json_encode(stacklight_recovery_hashes($codes), JSON_THROW_ON_ERROR)
        );
        return $codes;
    });
    if ($codes === []) {
        $_SESSION['flash'] = 'Введите текущий код из приложения, чтобы выпустить новые резервные коды.';
        $_SESSION['flash_error'] = true;
        header('Location: ' . admin_url('security'));
        exit;
    }
    $_SESSION['recovery_codes'] = $codes;
    $_SESSION['flash'] = 'Новые резервные коды выпущены. Старые больше не действуют.';
    header('Location: ' . admin_url('security'));
    exit;
}

if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'status') {
    admin_check_csrf();
    $table = (string) ($_POST['table'] ?? '');
    $allowed = [
        'leads' => ['new', 'in_progress', 'done', 'spam'],
        'messages' => ['new', 'in_progress', 'done', 'spam'],
        'subscribers' => ['pending', 'subscribed', 'unsubscribed'],
    ];
    if (!isset($allowed[$table])) {
        http_response_code(400);
        exit('Bad table');
    }
    $status = (string) ($_POST['status'] ?? '');
    if (!in_array($status, $allowed[$table], true)) {
        http_response_code(400);
        exit('Bad status');
    }
    $id = filter_var($_POST['id'] ?? null, FILTER_VALIDATE_INT, ['options' => ['min_range' => 1]]);
    if ($id === false || $id === null) {
        http_response_code(400);
        exit('Bad id');
    }
    $stmt = $db->prepare("UPDATE {$table} SET status = ? WHERE id = ?");
    $stmt->execute([$status, $id]);
    $_SESSION['flash'] = 'Статус обновлён.';
    header('Location: ' . admin_url((string) ($_POST['view'] ?? 'leads')));
    exit;
}

if (
    ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST'
    && ($_POST['action'] ?? '') === 'export'
) {
    admin_check_csrf();
    $payload = [
        'exported_at' => gmdate('c'),
        'subscribers' => $db->query('SELECT id, email, source, page, status, confirmed_at, welcome_step, created_at, updated_at FROM subscribers ORDER BY id')->fetchAll(),
        'leads' => $db->query('SELECT id, name, contact, task, budget, timeline, message, page, status, created_at FROM leads ORDER BY id')->fetchAll(),
        'messages' => $db->query('SELECT id, name, email, topic, message, page, status, created_at FROM messages ORDER BY id')->fetchAll(),
    ];
    header('Content-Type: application/json; charset=utf-8');
    header('Content-Disposition: attachment; filename="stacklight-export-' . gmdate('Y-m-d') . '.json"');
    echo json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    exit;
}

$view = (string) ($_GET['view'] ?? 'leads');
if (!in_array($view, ['leads', 'messages', 'subscribers', 'stats', 'security'], true)) {
    $view = 'leads';
}
$flash = (string) ($_SESSION['flash'] ?? '');
$flashError = !empty($_SESSION['flash_error']);
unset($_SESSION['flash'], $_SESSION['flash_error']);
$recoveryCodes = [];
if (isset($_SESSION['recovery_codes']) && is_array($_SESSION['recovery_codes'])) {
    $recoveryCodes = $_SESSION['recovery_codes'];
    unset($_SESSION['recovery_codes']);
}

$counts = [
    'leads' => (int) $db->query("SELECT COUNT(*) FROM leads WHERE status = 'new'")->fetchColumn(),
    'messages' => (int) $db->query("SELECT COUNT(*) FROM messages WHERE status = 'new'")->fetchColumn(),
    'subscribers' => (int) $db->query("SELECT COUNT(*) FROM subscribers WHERE status = 'subscribed'")->fetchColumn(),
    'pending' => (int) $db->query("SELECT COUNT(*) FROM subscribers WHERE status = 'pending'")->fetchColumn(),
    'security' => 0,
];

$labels = [
    'leads' => 'Заявки',
    'messages' => 'Сообщения',
    'subscribers' => 'Подписчики',
    'stats' => 'Статистика',
    'security' => 'Безопасность',
];

$rows = [];
if ($view === 'leads') {
    $rows = $db->query('SELECT id, name, contact, task, budget, timeline, message, page, status, created_at FROM leads ORDER BY id DESC LIMIT 300')->fetchAll();
} elseif ($view === 'messages') {
    $rows = $db->query('SELECT id, name, email, topic, message, page, status, created_at FROM messages ORDER BY id DESC LIMIT 300')->fetchAll();
} elseif ($view === 'subscribers') {
    $rows = $db->query('SELECT id, email, source, page, status, confirmed_at, welcome_step, created_at, updated_at FROM subscribers ORDER BY id DESC LIMIT 300')->fetchAll();
}

$nav = '';
foreach ($labels as $key => $label) {
    $nav .= '<a class="' . ($view === $key ? 'active' : '') . '" href="' . h(admin_url($key)) . '">'
        . h($label) . (isset($counts[$key]) ? ' <span class="muted">' . $counts[$key] . '</span>' : '') . '</a>';
}
$nav .= '<form method="post" action="admin.php" class="nav-export">'
    . '<input type="hidden" name="action" value="export">'
    . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
    . '<button type="submit">Экспорт JSON</button></form>';

$header = '<header><strong>Stacklight · панель</strong><nav>' . $nav . '</nav>'
    . '<form method="post" action="admin.php" class="logout"><input type="hidden" name="action" value="logout">'
    . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '"><button type="submit">Выйти</button></form></header>';

$body = $header . '<main>';
if ($flash !== '') {
    $body .= '<div class="notice' . ($flashError ? ' error' : '') . '">' . h($flash) . '</div>';
}
$body .= '<div class="cards">'
    . '<div class="card"><b>' . $counts['leads'] . '</b><span>новых заявок</span></div>'
    . '<div class="card"><b>' . $counts['messages'] . '</b><span>новых сообщений</span></div>'
    . '<div class="card"><b>' . $counts['subscribers'] . '</b><span>активных подписчиков</span></div>'
    . '<div class="card"><b>' . $counts['pending'] . '</b><span>ждут подтверждения</span></div>'
    . '</div>';

if ($view === 'stats') {
    $metricLabels = [
        'quiz_complete' => 'Завершения подбора',
        'quiz_tool_click' => 'Переходы к инструментам',
        'search_no_results' => 'Поиски без результатов',
        'signup_confirmed' => 'Подтверждённые подписки',
    ];
    $days = [];
    $metrics = $db->query(
        "SELECT day, event, count FROM daily_metrics WHERE day BETWEEN date('now', '-29 days') AND date('now') ORDER BY day DESC"
    );
    foreach ($metrics as $metric) {
        $days[$metric['day']][$metric['event']] = (int) $metric['count'];
    }

    $body .= '<h1>Статистика за 30 дней</h1>';
    if (!$days) {
        $body .= '<div class="empty">Событий пока нет.</div>';
    } else {
        $body .= '<div class="table-scroll"><table class="table"><thead><tr><th scope="col">Дата (UTC)</th>';
        foreach ($metricLabels as $label) {
            $body .= '<th scope="col">' . h($label) . '</th>';
        }
        $body .= '</tr></thead><tbody>';
        foreach ($days as $day => $totals) {
            $body .= '<tr><th scope="row">' . h($day) . '</th>';
            foreach (array_keys($metricLabels) as $event) {
                $body .= '<td>' . ($totals[$event] ?? 0) . '</td>';
            }
            $body .= '</tr>';
        }
        $body .= '</tbody></table></div>';
    }
    admin_page('Статистика', $body . '</main>');
    exit;
}

if ($view === 'security') {
    $totpEnabled = $totpSecret !== '';
    $body .= '<section class="panel"><h2>Двухфакторная аутентификация</h2>';
    if ($totpEnabled) {
        $hashes = json_decode(stacklight_setting_get($db, 'admin_recovery_hashes'), true);
        $left = is_array($hashes) ? count($hashes) : 0;
        $body .= '<p><span class="status done">включена</span> Резервных кодов осталось: <b>' . $left . '</b>.</p>'
            . '<p class="muted">Код из приложения запрашивается после пароля. Резервный код одноразовый.</p>';
        if ($recoveryCodes) {
            $body .= '<div class="notice"><b>Сохраните резервные коды.</b> Они показываются один раз.</div>'
                . '<div class="codes">';
            foreach ($recoveryCodes as $code) {
                $body .= '<code>' . h($code) . '</code>';
            }
            $body .= '</div>';
        }
        $body .= '<form method="post" action="admin.php" class="inline-form">'
            . '<input type="hidden" name="action" value="disable_2fa">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<label for="disable-code">Текущий код, чтобы отключить</label>'
            . '<input id="disable-code" name="code" type="text" inputmode="numeric" autocomplete="one-time-code" required>'
            . '<button type="submit">Отключить 2FA</button></form>'
            . '<form method="post" action="admin.php" class="inline-form">'
            . '<input type="hidden" name="action" value="new_recovery">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<label for="recovery-code">Текущий код, чтобы выпустить новые резервные коды</label>'
            . '<input id="recovery-code" name="code" type="text" inputmode="numeric" autocomplete="one-time-code" required>'
            . '<button type="submit">Новые резервные коды</button></form>';
    } else {
        if (empty($_SESSION['totp_candidate'])) {
            $_SESSION['totp_candidate'] = stacklight_totp_secret();
        }
        $candidate = (string) $_SESSION['totp_candidate'];
        $otpauth = 'otpauth://totp/' . rawurlencode('Stacklight:admin')
            . '?secret=' . rawurlencode($candidate)
            . '&issuer=' . rawurlencode('Stacklight')
            . '&algorithm=SHA1&digits=6&period=30';
        $body .= '<p><span class="status">выключена</span> Включите, чтобы панель была защищена не только паролем.</p>'
            . '<ol><li>Откройте приложение-аутентификатор (Google Authenticator, Aegis, 1Password).</li>'
            . '<li>Добавьте аккаунт вручную по секрету ниже или отсканируйте ссылку в приложении.</li>'
            . '<li>Введите шестизначный код и нажмите «Включить».</li></ol>'
            . '<p>Секрет: <code class="secret">' . h(chunk_split($candidate, 4, ' ')) . '</code></p>'
            . '<p class="muted" style="word-break:break-all">otpauth-ссылка: <code>' . h($otpauth) . '</code></p>'
            . '<form method="post" action="admin.php" class="inline-form">'
            . '<input type="hidden" name="action" value="enable_2fa">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<label for="enable-code">Код из приложения</label>'
            . '<input id="enable-code" name="code" type="text" inputmode="numeric" autocomplete="one-time-code" required>'
            . '<button type="submit">Включить 2FA</button></form>';
    }
    $body .= '<p class="muted">Сброс при потере телефона: запустите <code>php api/reset_2fa.php</code> на сервере (CLI, без веб-доступа).</p>'
        . '</section></main>';
    admin_page('Безопасность', $body);
    exit;
}

if (!$rows) {
    $body .= '<div class="empty">Пока пусто. Данные появятся после отправки формы на сайте.</div>';
} else {
    $body .= '<table><thead><tr>';
    if ($view === 'leads') {
        $body .= '<th>ID</th><th>Дата</th><th>Имя / контакт</th><th>Задача</th><th>Бюджет / сроки</th><th>Сообщение</th><th>Статус</th>';
    } elseif ($view === 'messages') {
        $body .= '<th>ID</th><th>Дата</th><th>Имя / email</th><th>Тема</th><th>Сообщение</th><th>Статус</th>';
    } else {
        $body .= '<th>ID</th><th>Дата</th><th>Email</th><th>Источник</th><th>Страница</th><th>Подтверждён</th><th>Статус</th>';
    }
    $body .= '</tr></thead><tbody>';

    foreach ($rows as $row) {
        $rowId = (int) $row['id'];
        $status = (string) $row['status'];
        $body .= '<tr>';
        $body .= '<td>' . $rowId . '</td>';
        $body .= '<td><span class="muted">' . h($row['created_at']) . '</span></td>';
        if ($view === 'leads') {
            $body .= '<td><b>' . h($row['name']) . '</b><br><span class="muted">' . h($row['contact']) . '</span></td>';
            $body .= '<td>' . h($row['task']) . '</td>';
            $body .= '<td>' . h($row['budget']) . '<br><span class="muted">' . h($row['timeline']) . '</span></td>';
            $body .= '<td class="message">' . h($row['message']) . '<div class="muted">' . h($row['page']) . '</div></td>';
        } elseif ($view === 'messages') {
            $body .= '<td><b>' . h($row['name']) . '</b><br><span class="muted">' . h($row['email']) . '</span></td>';
            $body .= '<td>' . h($row['topic']) . '</td>';
            $body .= '<td class="message">' . h($row['message']) . '<div class="muted">' . h($row['page']) . '</div></td>';
        } else {
            $body .= '<td><b>' . h($row['email']) . '</b></td>';
            $body .= '<td>' . h($row['source']) . '</td>';
            $body .= '<td class="muted">' . h($row['page']) . '</td>';
            $body .= '<td class="muted">' . h($row['confirmed_at'] !== '' ? $row['confirmed_at'] : '—') . '</td>';
        }
        $statusLabels = [
            'pending' => 'ждёт подтверждения',
            'subscribed' => 'подписан',
            'unsubscribed' => 'отписан',
            'new' => 'новая',
            'in_progress' => 'в работе',
            'done' => 'готово',
            'spam' => 'спам',
        ];
        $statusLabel = $statusLabels[$status] ?? $status;
        $body .= '<td><span class="status ' . h($status) . '">' . h($statusLabel) . '</span>';
        if ($view === 'subscribers') {
            if ($status === 'pending') {
                $next = 'subscribed';
                $actionLabel = 'Подтвердить';
            } elseif ($status === 'subscribed') {
                $next = 'unsubscribed';
                $actionLabel = 'Отписать';
            } else {
                $next = 'subscribed';
                $actionLabel = 'Вернуть';
            }
        } else {
            $next = $status === 'new' ? 'in_progress' : ($status === 'in_progress' ? 'done' : 'new');
            $actionLabel = $next === 'in_progress' ? 'В работу' : ($next === 'done' ? 'Готово' : 'Вернуть');
        }
        $body .= '<div class="actions"><form method="post" action="admin.php">'
            . '<input type="hidden" name="action" value="status">'
            . '<input type="hidden" name="table" value="' . h($view) . '">'
            . '<input type="hidden" name="id" value="' . $rowId . '">'
            . '<input type="hidden" name="view" value="' . h($view) . '">'
            . '<input type="hidden" name="status" value="' . h($next) . '">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<button type="submit">' . h($actionLabel) . '</button></form></div></td>';
        $body .= '</tr>';
    }
    $body .= '</tbody></table>';
}
$body .= '</main>';

admin_page($labels[$view], $body);
