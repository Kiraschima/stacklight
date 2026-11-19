<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

header('X-Content-Type-Options: nosniff');
header('X-Frame-Options: DENY');
header('Referrer-Policy: no-referrer');
header('Cache-Control: no-store, max-age=0');
header('X-Robots-Tag: noindex, nofollow');

if (session_status() !== PHP_SESSION_ACTIVE) {
    session_name('stacklight_admin');
    session_set_cookie_params([
        'lifetime' => 0,
        'path' => '/api/',
        'secure' => stacklight_is_https(),
        'httponly' => true,
        'samesite' => 'Strict',
    ]);
    ini_set('session.use_strict_mode', '1');
    session_start();
}

function h($value): string
{
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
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
    $sent = (string) ($_POST['csrf'] ?? $_GET['csrf'] ?? '');
    if ($sent === '' || !hash_equals(admin_csrf(), $sent)) {
        http_response_code(403);
        exit('CSRF check failed');
    }
}

function admin_page(string $title, string $body, int $status = 200): void
{
    http_response_code($status);
    header('Content-Type: text/html; charset=utf-8');
    $csrf = h(admin_csrf());
    echo '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1">'
        . '<meta name="robots" content="noindex,nofollow">'
        . '<title>' . h($title) . ' — Stacklight</title><style>'
        . ':root{--ink:#1c1b19;--muted:#5f5b51;--paper:#f2ede2;--card:#faf6ec;--line:#d4ccbc;--accent:#c23a16;--ok:#3f6b40}'
        . '*{box-sizing:border-box}body{margin:0;background:var(--paper);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,sans-serif}'
        . 'a{color:var(--accent)}header{display:flex;gap:16px;align-items:center;justify-content:space-between;padding:16px 24px;border-bottom:1px solid var(--line);background:var(--card);flex-wrap:wrap}'
        . 'header strong{font-size:18px}nav a{margin-right:14px;text-decoration:none;color:var(--ink)}nav a.active{color:var(--accent);font-weight:600}'
        . 'main{max-width:1200px;margin:0 auto;padding:24px}'
        . '.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin-bottom:24px}'
        . '.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px}.card b{display:block;font-size:28px}.card span{color:var(--muted)}'
        . 'table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);font-size:14px}'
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
        . '</style></head><body>' . $body . '</body></html>';
}

$config = stacklight_config();
$configured = trim((string) $config['admin_token']);

if ($configured === '') {
    admin_page(
        'Пароль не задан',
        '<main><div class="login"><h1>Пароль не задан</h1>'
        . '<p>Создайте <code>api/config.php</code> или <code>stacklight-config.php</code> вне сайта и задайте <code>admin_token</code> случайной строкой длиной не менее 24 символов.</p>'
        . '<p class="muted">Файл <code>config.example.php</code> лежит рядом с API и не является действующей конфигурацией.</p>'
        . '</div></main>',
        503
    );
    exit;
}

$db = null;
try {
    $db = stacklight_db();
} catch (Throwable $e) {
    error_log('Stacklight admin DB error: ' . $e->getMessage());
    admin_page(
        'База недоступна',
        '<main><div class="login"><h1>База недоступна</h1><p>Проверьте права на каталог <code>stacklight-data</code> и наличие <code>pdo_sqlite</code>.</p></div></main>',
        503
    );
    exit;
}

$loggedIn = !empty($_SESSION['admin']);
$error = '';

if (!$loggedIn && ($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'login') {
    admin_check_csrf();
    $ipHash = stacklight_ip_hash(stacklight_client_ip());
    $retry = stacklight_rate_limit($db, 'admin_login', $ipHash, 5, 900);
    if ($retry > 0) {
        $error = 'Слишком много попыток. Повторите через ' . max(1, (int) ceil($retry / 60)) . ' мин.';
    } else {
        $token = (string) ($_POST['token'] ?? '');
        $matches = $configured !== '' && str_starts_with($configured, '$')
            ? password_verify($token, $configured)
            : hash_equals($configured, $token);
        if ($matches) {
            session_regenerate_id(true);
            $_SESSION['admin'] = true;
            $_SESSION['csrf'] = bin2hex(random_bytes(32));
            header('Location: admin.php');
            exit;
        }
        $error = 'Неверный пароль.';
    }
}

if (!$loggedIn) {
    $body = '<main><div class="login"><h1>Stacklight</h1><p>Вход в панель заявок, сообщений и подписчиков.</p>'
        . ($error !== '' ? '<div class="notice error">' . h($error) . '</div>' : '')
        . '<form method="post" action="admin.php"><input type="hidden" name="action" value="login">'
        . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
        . '<label for="token">Пароль администратора</label><input id="token" name="token" type="password" autocomplete="current-password" required>'
        . '<button type="submit">Войти</button></form>'
        . '<p class="muted">Доступ только по HTTPS. Кука сессии HttpOnly, SameSite=Strict.</p></div></main>';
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

if (($_SERVER['REQUEST_METHOD'] ?? '') === 'POST' && ($_POST['action'] ?? '') === 'status') {
    admin_check_csrf();
    $table = (string) ($_POST['table'] ?? '');
    $allowed = [
        'leads' => ['new', 'in_progress', 'done', 'spam'],
        'messages' => ['new', 'in_progress', 'done', 'spam'],
        'subscribers' => ['subscribed', 'unsubscribed'],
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

if (isset($_GET['export']) && $_GET['export'] === 'json') {
    admin_check_csrf();
    $payload = [
        'exported_at' => gmdate('c'),
        'subscribers' => $db->query('SELECT id, email, source, page, status, created_at, updated_at FROM subscribers ORDER BY id')->fetchAll(),
        'leads' => $db->query('SELECT id, name, contact, task, budget, timeline, message, page, status, created_at FROM leads ORDER BY id')->fetchAll(),
        'messages' => $db->query('SELECT id, name, email, topic, message, page, status, created_at FROM messages ORDER BY id')->fetchAll(),
    ];
    header('Content-Type: application/json; charset=utf-8');
    header('Content-Disposition: attachment; filename="stacklight-export-' . gmdate('Y-m-d') . '.json"');
    echo json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
    exit;
}

$view = (string) ($_GET['view'] ?? 'leads');
if (!in_array($view, ['leads', 'messages', 'subscribers'], true)) {
    $view = 'leads';
}
$flash = (string) ($_SESSION['flash'] ?? '');
unset($_SESSION['flash']);

$counts = [
    'leads' => (int) $db->query("SELECT COUNT(*) FROM leads WHERE status = 'new'")->fetchColumn(),
    'messages' => (int) $db->query("SELECT COUNT(*) FROM messages WHERE status = 'new'")->fetchColumn(),
    'subscribers' => (int) $db->query("SELECT COUNT(*) FROM subscribers WHERE status = 'subscribed'")->fetchColumn(),
];

$labels = [
    'leads' => 'Заявки',
    'messages' => 'Сообщения',
    'subscribers' => 'Подписчики',
];

$rows = [];
if ($view === 'leads') {
    $rows = $db->query('SELECT id, name, contact, task, budget, timeline, message, page, status, created_at FROM leads ORDER BY id DESC LIMIT 300')->fetchAll();
} elseif ($view === 'messages') {
    $rows = $db->query('SELECT id, name, email, topic, message, page, status, created_at FROM messages ORDER BY id DESC LIMIT 300')->fetchAll();
} else {
    $rows = $db->query('SELECT id, email, source, page, status, created_at, updated_at FROM subscribers ORDER BY id DESC LIMIT 300')->fetchAll();
}

$nav = '';
foreach ($labels as $key => $label) {
    $nav .= '<a class="' . ($view === $key ? 'active' : '') . '" href="' . h(admin_url($key)) . '">'
        . h($label) . ' <span class="muted">' . $counts[$key] . '</span></a>';
}
$nav .= '<a href="' . h(admin_url($view, ['export' => 'json', 'csrf' => admin_csrf()])) . '">Экспорт JSON</a>';

$header = '<header><strong>Stacklight · панель</strong><nav>' . $nav . '</nav>'
    . '<form method="post" action="admin.php" class="logout"><input type="hidden" name="action" value="logout">'
    . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '"><button type="submit">Выйти</button></form></header>';

$body = $header . '<main>';
if ($flash !== '') {
    $body .= '<div class="notice">' . h($flash) . '</div>';
}
$body .= '<div class="cards">'
    . '<div class="card"><b>' . $counts['leads'] . '</b><span>новых заявок</span></div>'
    . '<div class="card"><b>' . $counts['messages'] . '</b><span>новых сообщений</span></div>'
    . '<div class="card"><b>' . $counts['subscribers'] . '</b><span>активных подписчиков</span></div>'
    . '</div>';

if (!$rows) {
    $body .= '<div class="empty">Пока пусто. Данные появятся после отправки формы на сайте.</div>';
} else {
    $body .= '<table><thead><tr>';
    if ($view === 'leads') {
        $body .= '<th>ID</th><th>Дата</th><th>Имя / контакт</th><th>Задача</th><th>Бюджет / сроки</th><th>Сообщение</th><th>Статус</th>';
    } elseif ($view === 'messages') {
        $body .= '<th>ID</th><th>Дата</th><th>Имя / email</th><th>Тема</th><th>Сообщение</th><th>Статус</th>';
    } else {
        $body .= '<th>ID</th><th>Дата</th><th>Email</th><th>Источник</th><th>Страница</th><th>Статус</th>';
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
        }
        $body .= '<td><span class="status ' . h($status) . '">' . h($status) . '</span>';
        $next = $view === 'subscribers'
            ? ($status === 'subscribed' ? 'unsubscribed' : 'subscribed')
            : ($status === 'new' ? 'in_progress' : ($status === 'in_progress' ? 'done' : 'new'));
        $body .= '<div class="actions"><form method="post" action="admin.php">'
            . '<input type="hidden" name="action" value="status">'
            . '<input type="hidden" name="table" value="' . h($view) . '">'
            . '<input type="hidden" name="id" value="' . $rowId . '">'
            . '<input type="hidden" name="view" value="' . h($view) . '">'
            . '<input type="hidden" name="status" value="' . h($next) . '">'
            . '<input type="hidden" name="csrf" value="' . h(admin_csrf()) . '">'
            . '<button type="submit">' . h($next) . '</button></form></div></td>';
        $body .= '</tr>';
    }
    $body .= '</tbody></table>';
}
$body .= '</main>';

admin_page($labels[$view], $body);
