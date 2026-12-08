<?php
declare(strict_types=1);

/**
 * Stacklight API: configuration, storage, validation and helpers.
 *
 * Public endpoints include this file, call stacklight_handle() and never
 * output anything before stacklight_json(). Secrets are read from
 * stacklight-config.php outside public_html or api/config.php inside it.
 * Both real config files are excluded from git and blocked by .htaccess.
 */

const STACKLIGHT_API_VERSION = '1.0.0';
ini_set('display_errors', '0');

function stacklight_config(): array
{
    static $config = null;
    if (is_array($config)) {
        return $config;
    }

    $defaults = [
        'admin_token' => '',
        'ip_salt' => '',
        'secret_key' => '',
        'data_dir' => '',
        'notify_email' => '',
        'from_email' => '',
        'telegram_bot_token' => '',
        'telegram_chat_id' => '',
        'trust_proxy' => false,
        'trusted_proxies' => [],
        'mail_transport' => 'mail',
        'backup_key' => '',
        'cron_key' => '',
        'newsletter' => [
            'double_opt_in' => true,
            'welcome_sequence' => true,
            'site_url' => '',
            'from_name' => 'Stacklight',
        ],
        'rate_limits' => [
            'subscribe' => [5, 600],
            'lead' => [3, 3600],
            'contact' => [5, 3600],
            'metrics' => [60, 600],
            'admin_login' => [5, 900],
            'admin_2fa' => [8, 900],
        ],
    ];

    $paths = [];
    $env = getenv('STACKLIGHT_CONFIG');
    if (is_string($env) && $env !== '') {
        $paths[] = $env;
    }
    $paths[] = dirname(__DIR__, 2) . DIRECTORY_SEPARATOR . 'stacklight-config.php';
    $paths[] = __DIR__ . DIRECTORY_SEPARATOR . 'config.php';

    $loaded = [];
    foreach ($paths as $path) {
        if (is_file($path) && is_readable($path)) {
            $value = require $path;
            if (is_array($value)) {
                $loaded = $value;
                break;
            }
        }
    }

    $config = array_replace_recursive($defaults, $loaded);
    $config['admin_token'] = trim((string) $config['admin_token']);
    $config['ip_salt'] = trim((string) $config['ip_salt']);
    $config['secret_key'] = trim((string) $config['secret_key']);
    $config['data_dir'] = trim((string) $config['data_dir']);
    $config['notify_email'] = trim((string) $config['notify_email']);
    $config['from_email'] = trim((string) $config['from_email']);
    $config['telegram_bot_token'] = trim((string) $config['telegram_bot_token']);
    $config['telegram_chat_id'] = trim((string) $config['telegram_chat_id']);
    $config['trust_proxy'] = filter_var($config['trust_proxy'], FILTER_VALIDATE_BOOLEAN);
    $proxies = is_array($config['trusted_proxies']) ? $config['trusted_proxies'] : [];
    $config['trusted_proxies'] = array_values(array_filter(
        array_map(static fn ($value): string => trim((string) $value), $proxies),
        static fn (string $value): bool => $value !== ''
    ));
    $config['mail_transport'] = strtolower(trim((string) $config['mail_transport']));
    if (!in_array($config['mail_transport'], ['mail', 'log'], true)) {
        $config['mail_transport'] = 'mail';
    }
    $config['backup_key'] = trim((string) $config['backup_key']);
    $config['cron_key'] = trim((string) $config['cron_key']);
    if (!is_array($config['newsletter'])) {
        $config['newsletter'] = $defaults['newsletter'];
    }
    $config['newsletter']['double_opt_in'] = filter_var(
        $config['newsletter']['double_opt_in'] ?? true,
        FILTER_VALIDATE_BOOLEAN
    );
    $config['newsletter']['welcome_sequence'] = filter_var(
        $config['newsletter']['welcome_sequence'] ?? true,
        FILTER_VALIDATE_BOOLEAN
    );
    $config['newsletter']['site_url'] = rtrim(trim((string) ($config['newsletter']['site_url'] ?? '')), '/');
    $config['newsletter']['from_name'] = trim((string) ($config['newsletter']['from_name'] ?? 'Stacklight'));
    if ($config['newsletter']['from_name'] === '') {
        $config['newsletter']['from_name'] = 'Stacklight';
    }
    if (!is_array($config['rate_limits'])) {
        $config['rate_limits'] = $defaults['rate_limits'];
    }

    return $config;
}

function stacklight_trust_proxy(): bool
{
    $config = stacklight_config();
    if (!$config['trust_proxy']) {
        return false;
    }
    $proxies = $config['trusted_proxies'];
    if (!is_array($proxies) || $proxies === []) {
        return false;
    }
    $remote = trim((string) ($_SERVER['REMOTE_ADDR'] ?? ''));
    if ($remote === '') {
        return false;
    }
    foreach ($proxies as $proxy) {
        if (is_string($proxy) && hash_equals($proxy, $remote)) {
            return true;
        }
    }
    return false;
}

function stacklight_is_https(): bool
{
    $https = strtolower((string) ($_SERVER['HTTPS'] ?? ''));
    if ($https !== '' && $https !== 'off' && $https !== '0') {
        return true;
    }
    if (stacklight_trust_proxy()) {
        $proto = strtolower((string) ($_SERVER['HTTP_X_FORWARDED_PROTO'] ?? ''));
        if ($proto === 'https') {
            return true;
        }
    }
    return (int) ($_SERVER['SERVER_PORT'] ?? 0) === 443;
}

function stacklight_data_dir(array $config): string
{
    static $dir = null;
    if (is_string($dir)) {
        return $dir;
    }

    $configured = trim((string) $config['data_dir']);
    $candidate = $configured !== ''
        ? $configured
        : dirname(__DIR__, 2) . DIRECTORY_SEPARATOR . 'stacklight-data';
    if (
        $configured === ''
        && !is_file($candidate . DIRECTORY_SEPARATOR . 'stacklight.sqlite')
        && is_file(__DIR__ . DIRECTORY_SEPARATOR . 'data' . DIRECTORY_SEPARATOR . 'stacklight.sqlite')
    ) {
        throw new RuntimeException('Move the existing data directory outside the web root and configure data_dir');
    }
    if (!is_dir($candidate)) {
        @mkdir($candidate, 0700, true);
    }
    $resolved = realpath($candidate);
    if ($resolved === false || !is_dir($resolved) || !is_writable($resolved)) {
        throw new RuntimeException('Data directory is not writable');
    }
    $path = DIRECTORY_SEPARATOR === '\\' ? strtolower($resolved) : $resolved;
    $roots = [dirname(__DIR__), (string) ($_SERVER['DOCUMENT_ROOT'] ?? '')];
    foreach ($roots as $root) {
        $webRoot = $root === '' ? false : realpath($root);
        if ($webRoot !== false) {
            $webRoot = DIRECTORY_SEPARATOR === '\\' ? strtolower($webRoot) : $webRoot;
            if ($path === $webRoot || str_starts_with($path, rtrim($webRoot, DIRECTORY_SEPARATOR) . DIRECTORY_SEPARATOR)) {
                throw new RuntimeException('Data directory must be outside the web root');
            }
        }
    }

    $dir = $resolved;
    return $dir;
}

function stacklight_db(): PDO
{
    static $db = null;
    if ($db instanceof PDO) {
        return $db;
    }

    $config = stacklight_config();
    $path = stacklight_data_dir($config) . DIRECTORY_SEPARATOR . 'stacklight.sqlite';
    if (!is_file($path)) {
        @touch($path);
    }
    @chmod($path, 0600);
    $db = new PDO('sqlite:' . $path, null, null, [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
        PDO::ATTR_EMULATE_PREPARES => false,
    ]);
    $db->exec('PRAGMA busy_timeout = 5000');
    $db->exec('PRAGMA journal_mode = WAL');
    $db->exec('PRAGMA foreign_keys = ON');
    stacklight_migrate($db);

    return $db;
}

function stacklight_migrate(PDO $db): void
{
    $version = (int) $db->query('PRAGMA user_version')->fetchColumn();
    if ($version >= 3) {
        return;
    }

    $db->exec('BEGIN IMMEDIATE');
    try {
        $version = (int) $db->query('PRAGMA user_version')->fetchColumn();
        if ($version < 1) {
            $db->exec(
                'CREATE TABLE IF NOT EXISTS subscribers (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT NOT NULL UNIQUE,
                    source TEXT NOT NULL DEFAULT \'\',
                    page TEXT NOT NULL DEFAULT \'\',
                    status TEXT NOT NULL DEFAULT \'subscribed\',
                    ip_hash TEXT NOT NULL DEFAULT \'\',
                    user_agent TEXT NOT NULL DEFAULT \'\',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )'
            );
            $db->exec(
                'CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    contact TEXT NOT NULL,
                    task TEXT NOT NULL DEFAULT \'\',
                    budget TEXT NOT NULL DEFAULT \'\',
                    timeline TEXT NOT NULL DEFAULT \'\',
                    message TEXT NOT NULL DEFAULT \'\',
                    page TEXT NOT NULL DEFAULT \'\',
                    status TEXT NOT NULL DEFAULT \'new\',
                    ip_hash TEXT NOT NULL DEFAULT \'\',
                    user_agent TEXT NOT NULL DEFAULT \'\',
                    created_at TEXT NOT NULL
                )'
            );
            $db->exec(
                'CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    topic TEXT NOT NULL DEFAULT \'\',
                    message TEXT NOT NULL,
                    page TEXT NOT NULL DEFAULT \'\',
                    status TEXT NOT NULL DEFAULT \'new\',
                    ip_hash TEXT NOT NULL DEFAULT \'\',
                    user_agent TEXT NOT NULL DEFAULT \'\',
                    created_at TEXT NOT NULL
                )'
            );
            $db->exec(
                'CREATE TABLE IF NOT EXISTS rate_limits (
                    bucket TEXT PRIMARY KEY,
                    hits INTEGER NOT NULL,
                    reset_at INTEGER NOT NULL
                )'
            );
            $db->exec('CREATE INDEX IF NOT EXISTS idx_leads_created ON leads(created_at)');
            $db->exec('CREATE INDEX IF NOT EXISTS idx_messages_created ON messages(created_at)');
            $db->exec('CREATE INDEX IF NOT EXISTS idx_subscribers_created ON subscribers(created_at)');
        }

        if ($version < 2) {
            $columns = [];
            foreach ($db->query('PRAGMA table_info(subscribers)')->fetchAll() as $column) {
                $columns[(string) $column['name']] = true;
            }
            $additions = [
                'confirm_hash' => 'TEXT NOT NULL DEFAULT \'\'',
                'confirm_expires_at' => 'TEXT NOT NULL DEFAULT \'\'',
                'confirmed_at' => 'TEXT NOT NULL DEFAULT \'\'',
                'unsubscribe_token' => 'TEXT NOT NULL DEFAULT \'\'',
                'welcome_step' => 'INTEGER NOT NULL DEFAULT 0',
                'last_sent_at' => 'TEXT NOT NULL DEFAULT \'\'',
            ];
            foreach ($additions as $name => $type) {
                if (!isset($columns[$name])) {
                    $db->exec('ALTER TABLE subscribers ADD COLUMN ' . $name . ' ' . $type);
                }
            }
            $db->exec(
                'CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL DEFAULT \'\',
                    updated_at TEXT NOT NULL
                )'
            );
            $db->exec('CREATE INDEX IF NOT EXISTS idx_subscribers_confirm ON subscribers(confirm_hash)');
            $db->exec('CREATE INDEX IF NOT EXISTS idx_subscribers_unsubscribe ON subscribers(unsubscribe_token)');
            $db->exec('CREATE INDEX IF NOT EXISTS idx_subscribers_status ON subscribers(status)');
        }

        if ($version < 3) {
            $db->exec(
                'CREATE TABLE IF NOT EXISTS daily_metrics (
                    day TEXT NOT NULL,
                    event TEXT NOT NULL,
                    count INTEGER NOT NULL,
                    PRIMARY KEY (day, event)
                ) WITHOUT ROWID'
            );
            $db->exec('PRAGMA user_version = 3');
        }
        $db->exec('COMMIT');
    } catch (Throwable $e) {
        try {
            $db->exec('ROLLBACK');
        } catch (Throwable $ignored) {
        }
        throw $e;
    }
}

function stacklight_json(int $status, array $payload): void
{
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store, max-age=0');
    header('X-Content-Type-Options: nosniff');
    header('X-Robots-Tag: noindex, nofollow');
    $json = json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
    if ($json === false) {
        http_response_code(500);
        $json = '{"ok":false,"error":"encoding","message":"Ошибка кодирования ответа."}';
    }
    echo $json;
    exit;
}

function stacklight_fail(int $status, string $code, string $message): void
{
    stacklight_json($status, [
        'ok' => false,
        'error' => $code,
        'message' => $message,
    ]);
}

function stacklight_handle(callable $handler): void
{
    try {
        $handler();
    } catch (Throwable $e) {
        error_log('Stacklight API error: ' . $e->getMessage());
        stacklight_fail(500, 'server_error', 'Внутренняя ошибка. Попробуйте позже.');
    }
}

function stacklight_host_only(string $host): string
{
    $host = strtolower(trim($host));
    if ($host === '') {
        return '';
    }
    if ($host[0] === '[') {
        $end = strpos($host, ']');
        return $end === false ? $host : substr($host, 1, $end - 1);
    }
    if (substr_count($host, ':') === 1) {
        $pos = strrpos($host, ':');
        if ($pos !== false) {
            return substr($host, 0, $pos);
        }
    }
    return $host;
}

function stacklight_check_origin(bool $sameOrigin = false): void
{
    $origin = trim((string) ($_SERVER['HTTP_ORIGIN'] ?? ''));
    $fetchSite = strtolower(trim((string) ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '')));
    if ($sameOrigin && in_array($fetchSite, ['same-site', 'cross-site'], true)) {
        stacklight_fail(403, 'cross_origin', 'Запрос с другого сайта отклонён.');
    }
    if ($origin === '') {
        if ($fetchSite === 'cross-site') {
            stacklight_fail(403, 'cross_origin', 'Запрос с другого сайта отклонён.');
        }
        return;
    }

    $parts = parse_url($origin);
    if (!is_array($parts) || empty($parts['scheme']) || empty($parts['host'])) {
        stacklight_fail(403, 'bad_origin', 'Некорректный источник запроса.');
    }
    $scheme = strtolower((string) $parts['scheme']);
    if ($scheme !== 'http' && $scheme !== 'https') {
        stacklight_fail(403, 'bad_origin', 'Некорректный источник запроса.');
    }
    $originHost = stacklight_host_only((string) $parts['host']);
    $authority = (string) ($_SERVER['HTTP_HOST'] ?? '');
    $requestHost = stacklight_host_only($authority);
    if ($originHost === '' || $requestHost === '' || !hash_equals($requestHost, $originHost)) {
        stacklight_fail(403, 'cross_origin', 'Запрос с другого сайта отклонён.');
    }
    if ($sameOrigin) {
        $requestScheme = stacklight_is_https() ? 'https' : 'http';
        $requestParts = parse_url($requestScheme . '://' . $authority);
        $canonical = parse_url(stacklight_config()['newsletter']['site_url']);
        // The configured public origin stays stable when a proxy terminates TLS.
        if (
            is_array($canonical)
            && in_array($canonical['scheme'] ?? '', ['https', 'http'], true)
            && stacklight_host_only($canonical['host'] ?? '') === $requestHost
        ) {
            $requestParts = $canonical;
            $requestScheme = $canonical['scheme'];
        }
        $defaultPort = $requestScheme === 'https' ? 443 : 80;
        if (
            $scheme !== $requestScheme
            || ($parts['port'] ?? $defaultPort) !== ($requestParts['port'] ?? $defaultPort)
            || isset($parts['user']) || isset($parts['pass']) || isset($parts['path'])
            || isset($parts['query']) || isset($parts['fragment'])
        ) {
            stacklight_fail(403, 'cross_origin', 'Запрос с другого сайта отклонён.');
        }
    }
}

function stacklight_json_body(bool $sameOrigin = false): array
{
    if (strtoupper((string) ($_SERVER['REQUEST_METHOD'] ?? '')) !== 'POST') {
        header('Allow: POST');
        stacklight_fail(405, 'method_not_allowed', 'Нужен POST-запрос.');
    }

    $length = (int) ($_SERVER['CONTENT_LENGTH'] ?? 0);
    if ($length > 32768) {
        stacklight_fail(413, 'payload_too_large', 'Слишком большой запрос.');
    }

    $raw = file_get_contents('php://input', false, null, 0, 32769);
    if ($raw === false || strlen($raw) > 32768) {
        stacklight_fail(413, 'payload_too_large', 'Слишком большой запрос.');
    }

    $contentType = strtolower(trim(explode(';', (string) ($_SERVER['CONTENT_TYPE'] ?? ''))[0]));
    if ($contentType !== 'application/json') {
        stacklight_fail(415, 'unsupported_media_type', 'Ожидается application/json.');
    }

    stacklight_check_origin($sameOrigin);

    $data = json_decode((string) $raw, true, 8);
    if (!is_array($data)) {
        stacklight_fail(400, 'invalid_json', 'Некорректный JSON.');
    }

    return $data;
}

function stacklight_client_ip(): string
{
    $remote = trim((string) ($_SERVER['REMOTE_ADDR'] ?? ''));
    if (stacklight_trust_proxy()) {
        $trusted = stacklight_config()['trusted_proxies'];
        $chain = explode(',', (string) ($_SERVER['HTTP_X_FORWARDED_FOR'] ?? ''));
        foreach (array_reverse($chain) as $hop) {
            $hop = trim($hop);
            if (filter_var($hop, FILTER_VALIDATE_IP) === false) {
                break;
            }
            $remote = $hop;
            if (!in_array($hop, $trusted, true)) {
                break;
            }
        }
    }
    return $remote !== '' ? $remote : 'unknown';
}

function stacklight_ip_hash(string $ip): string
{
    $config = stacklight_config();
    $salt = trim((string) $config['ip_salt']);
    $salt = $salt !== '' ? $salt : stacklight_persistent_salt($config);
    return hash('sha256', $salt . '|' . $ip);
}

function stacklight_persistent_salt(array $config): string
{
    $path = stacklight_data_dir($config) . DIRECTORY_SEPARATOR . 'ip-salt';
    $file = @fopen($path, 'c+b');
    if ($file === false) {
        throw new RuntimeException('Cannot open IP salt');
    }
    try {
        @chmod($path, 0600);
        if (!flock($file, LOCK_EX)) {
            throw new RuntimeException('Cannot lock IP salt');
        }
        $salt = trim((string) stream_get_contents($file));
        if ($salt !== '') {
            return $salt;
        }
        $salt = bin2hex(random_bytes(32));
        rewind($file);
        if (!ftruncate($file, 0) || fwrite($file, $salt) !== strlen($salt) || !fflush($file)) {
            ftruncate($file, 0);
            throw new RuntimeException('Cannot save IP salt');
        }
        return $salt;
    } finally {
        fclose($file);
    }
}

function stacklight_client_meta(array $data): array
{
    return [
        'ip_hash' => stacklight_ip_hash(stacklight_client_ip()),
        'user_agent' => stacklight_text($_SERVER['HTTP_USER_AGENT'] ?? '', 300),
        'page' => stacklight_text($data['page'] ?? '', 300),
    ];
}

function stacklight_text($value, int $max): string
{
    if (!is_scalar($value)) {
        return '';
    }
    $text = str_replace(["\r\n", "\r"], "\n", (string) $value);
    $clean = preg_replace('/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/u', '', $text);
    if (is_string($clean)) {
        $text = $clean;
    }
    $text = trim($text);
    if (function_exists('mb_substr')) {
        return mb_substr($text, 0, $max, 'UTF-8');
    }
    return substr($text, 0, $max);
}

function stacklight_email($value): string
{
    $email = strtolower(stacklight_text($value, 254));
    if ($email === '' || filter_var($email, FILTER_VALIDATE_EMAIL) === false) {
        stacklight_fail(422, 'invalid_email', 'Укажите корректный email.');
    }
    return $email;
}

function stacklight_required(array $data, string $key, string $label, int $max): string
{
    $value = stacklight_text($data[$key] ?? '', $max);
    if ($value === '') {
        stacklight_fail(422, 'missing_' . $key, 'Заполните поле «' . $label . '».');
    }
    return $value;
}

function stacklight_limit(array $config, string $action): array
{
    $limits = $config['rate_limits'][$action] ?? null;
    if (!is_array($limits) || count($limits) < 2) {
        return [5, 600];
    }
    return [
        max(1, (int) $limits[0]),
        max(60, (int) $limits[1]),
    ];
}

function stacklight_rate_limit(
    PDO $db,
    string $action,
    string $ipHash,
    int $limit,
    int $window
): int {
    $limit = max(1, $limit);
    $window = max(60, $window);
    $now = time();
    $bucket = $action . ':' . $ipHash;

    $db->exec('BEGIN IMMEDIATE');
    try {
        $stmt = $db->prepare('SELECT hits, reset_at FROM rate_limits WHERE bucket = ?');
        $stmt->execute([$bucket]);
        $row = $stmt->fetch();

        if (!$row) {
            $stmt = $db->prepare('INSERT INTO rate_limits (bucket, hits, reset_at) VALUES (?, 1, ?)');
            $stmt->execute([$bucket, $now + $window]);
            $retry = 0;
        } else {
            $hits = (int) $row['hits'];
            $reset = (int) $row['reset_at'];
            if ($reset <= $now) {
                $stmt = $db->prepare('UPDATE rate_limits SET hits = 1, reset_at = ? WHERE bucket = ?');
                $stmt->execute([$now + $window, $bucket]);
                $retry = 0;
            } elseif ($hits >= $limit) {
                $retry = max(1, $reset - $now);
            } else {
                $stmt = $db->prepare('UPDATE rate_limits SET hits = hits + 1 WHERE bucket = ?');
                $stmt->execute([$bucket]);
                $retry = 0;
            }
        }
        $db->exec('COMMIT');
    } catch (Throwable $e) {
        try {
            $db->exec('ROLLBACK');
        } catch (Throwable $ignored) {
        }
        throw $e;
    }

    if (random_int(1, 100) === 1) {
        $stmt = $db->prepare('DELETE FROM rate_limits WHERE reset_at < ?');
        $stmt->execute([$now - 86400]);
    }

    return $retry;
}

function stacklight_check_rate(array $config, PDO $db, string $action): void
{
    [$limit, $window] = stacklight_limit($config, $action);
    $ipHash = stacklight_ip_hash(stacklight_client_ip());
    $retry = stacklight_rate_limit($db, $action, $ipHash, $limit, $window);
    if ($retry > 0) {
        header('Retry-After: ' . $retry);
        stacklight_fail(429, 'rate_limited', 'Слишком много попыток. Попробуйте позже.');
    }
}

function stacklight_is_spam(array $data): bool
{
    if (stacklight_text($data['website'] ?? '', 200) !== '') {
        return true;
    }
    if (isset($data['elapsed_ms']) && is_numeric($data['elapsed_ms'])) {
        if ((int) $data['elapsed_ms'] >= 0 && (int) $data['elapsed_ms'] < 700) {
            return true;
        }
    }
    return false;
}

function stacklight_increment_metric(PDO $db, string $event, string $day): void
{
    $stmt = $db->prepare(
        'INSERT INTO daily_metrics (day, event, count) VALUES (?, ?, 1)
         ON CONFLICT(day, event) DO UPDATE SET count = count + 1'
    );
    $stmt->execute([$day, $event]);
}

function stacklight_too_many_links(string $text): bool
{
    return preg_match_all('~https?://~i', $text) > 5;
}

function stacklight_notify(string $subject, string $body): void
{
    $config = stacklight_config();
    $telegramToken = trim((string) $config['telegram_bot_token']);
    $telegramChat = trim((string) $config['telegram_chat_id']);
    if ($telegramToken !== '' && $telegramChat !== '') {
        $text = $subject . "\n\n" . $body;
        if (function_exists('mb_substr')) {
            $text = mb_substr($text, 0, 3900, 'UTF-8');
        } else {
            $text = substr($text, 0, 3900);
        }
        $url = 'https://api.telegram.org/bot' . rawurlencode($telegramToken) . '/sendMessage';
        $payload = http_build_query([
            'chat_id' => $telegramChat,
            'text' => $text,
            'disable_web_page_preview' => 'true',
        ]);
        if (function_exists('curl_init')) {
            $ch = curl_init($url);
            if ($ch !== false) {
                curl_setopt_array($ch, [
                    CURLOPT_POST => true,
                    CURLOPT_POSTFIELDS => $payload,
                    CURLOPT_RETURNTRANSFER => true,
                    CURLOPT_CONNECTTIMEOUT => 3,
                    CURLOPT_TIMEOUT => 5,
                ]);
                @curl_exec($ch);
                curl_close($ch);
            }
        } else {
            $context = stream_context_create([
                'http' => [
                    'method' => 'POST',
                    'header' => "Content-Type: application/x-www-form-urlencoded\r\n",
                    'content' => $payload,
                    'timeout' => 5,
                    'ignore_errors' => true,
                ],
            ]);
            @file_get_contents($url, false, $context);
        }
    }

    $to = trim((string) $config['notify_email']);
    if ($to === '' || filter_var($to, FILTER_VALIDATE_EMAIL) === false) {
        return;
    }
    $from = trim((string) $config['from_email']);
    if ($from === '' || filter_var($from, FILTER_VALIDATE_EMAIL) === false) {
        $host = stacklight_host_only((string) ($_SERVER['HTTP_HOST'] ?? ''));
        $host = strtolower((string) preg_replace('/[^a-z0-9.-]/i', '', $host));
        if ($host === '' || strpos($host, '.') === false) {
            $host = 'localhost';
        }
        $from = 'no-reply@' . $host;
    }
    $encodedSubject = '=?UTF-8?B?' . base64_encode($subject) . '?=';
    $headers = [
        'From: Stacklight <' . $from . '>',
        'Content-Type: text/plain; charset=UTF-8',
        'Content-Transfer-Encoding: 8bit',
    ];
    @mail($to, $encodedSubject, $body, implode("\r\n", $headers));
}

function stacklight_h($value): string
{
    return htmlspecialchars((string) $value, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
}

function stacklight_is_cli(): bool
{
    return PHP_SAPI === 'cli';
}

function stacklight_settings(PDO $db): void
{
    // The settings table is created by the migration; this guard keeps
    // old databases usable if a request races the first migration.
    $db->exec(
        'CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL DEFAULT \'\',
            updated_at TEXT NOT NULL
        )'
    );
}

function stacklight_setting_get(PDO $db, string $key): string
{
    stacklight_settings($db);
    $stmt = $db->prepare('SELECT value FROM settings WHERE key = ?');
    $stmt->execute([$key]);
    $value = $stmt->fetchColumn();
    return is_string($value) ? $value : '';
}

function stacklight_setting_set(PDO $db, string $key, string $value): void
{
    stacklight_settings($db);
    $stmt = $db->prepare(
        'INSERT INTO settings (key, value, updated_at) VALUES (?, ?, ?)
         ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at'
    );
    $stmt->execute([$key, $value, gmdate('c')]);
}

function stacklight_setting_delete(PDO $db, string $key): void
{
    stacklight_settings($db);
    $stmt = $db->prepare('DELETE FROM settings WHERE key = ?');
    $stmt->execute([$key]);
}

function stacklight_write_transaction(PDO $db, callable $write)
{
    $db->exec('BEGIN IMMEDIATE');
    try {
        $result = $write();
        $db->exec('COMMIT');
        return $result;
    } catch (Throwable $e) {
        $db->exec('ROLLBACK');
        throw $e;
    }
}

function stacklight_site_url(array $config): string
{
    $url = rtrim(trim((string) ($config['newsletter']['site_url'] ?? '')), '/');
    if ($url !== '') {
        $parts = parse_url($url);
        $scheme = is_array($parts) ? strtolower((string) ($parts['scheme'] ?? '')) : '';
        $host = is_array($parts) ? (string) ($parts['host'] ?? '') : '';
        $path = is_array($parts) ? (string) ($parts['path'] ?? '') : '';
        if (
            !is_array($parts)
            || !in_array($scheme, ['http', 'https'], true)
            || $host === ''
            || isset($parts['user'])
            || isset($parts['pass'])
            || isset($parts['query'])
            || isset($parts['fragment'])
            || ($path !== '' && $path !== '/')
        ) {
            throw new RuntimeException('newsletter.site_url is invalid');
        }
        return $url;
    }

    $host = stacklight_host_only((string) ($_SERVER['HTTP_HOST'] ?? ''));
    $host = strtolower((string) preg_replace('/[^a-z0-9.-]/i', '', $host));
    $local = in_array($host, ['localhost', '127.0.0.1', '::1'], true)
        || str_ends_with($host, '.localhost')
        || str_ends_with($host, '.test');
    if ($local) {
        $scheme = stacklight_is_https() ? 'https' : 'http';
        return $scheme . '://' . $host;
    }

    throw new RuntimeException('newsletter.site_url must be configured');
}

function stacklight_from_email(array $config): string
{
    $from = trim((string) $config['from_email']);
    if ($from !== '' && filter_var($from, FILTER_VALIDATE_EMAIL) !== false) {
        return $from;
    }
    $host = '';
    try {
        $host = (string) (parse_url(stacklight_site_url($config), PHP_URL_HOST) ?: '');
    } catch (Throwable $e) {
        $host = '';
    }
    $host = strtolower((string) preg_replace('/[^a-z0-9.-]/i', '', $host));
    if ($host === '') {
        $host = 'stacklight.by';
    }
    return 'no-reply@' . $host;
}

function stacklight_token(): string
{
    return bin2hex(random_bytes(32));
}

function stacklight_token_hash(string $token): string
{
    return hash('sha256', $token);
}

function stacklight_email_html(
    string $title,
    string $bodyHtml,
    string $unsubscribeUrl,
    string $preheader = ''
): string {
    $site = stacklight_site_url(stacklight_config());
    $unsubscribe = $unsubscribeUrl !== ''
        ? '<p style="margin:24px 0 0;font-size:12px;line-height:1.5;color:#7a7468">'
            . 'Вы получили письмо, потому что подписались на рассылку Stacklight. '
            . '<a href="' . stacklight_h($unsubscribeUrl) . '" style="color:#7a7468">Отписаться</a>.'
            . '</p>'
        : '';
    $pre = $preheader !== ''
        ? '<div style="display:none;max-height:0;overflow:hidden;opacity:0">' . stacklight_h($preheader) . '</div>'
        : '';
    return '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1"></head>'
        . '<body style="margin:0;padding:0;background:#f2ede2;color:#1c1b19;'
        . 'font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif">'
        . $pre
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f2ede2">'
        . '<tr><td style="padding:28px 16px">'
        . '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
        . 'style="max-width:560px;margin:0 auto;background:#faf6ec;border:1px solid #d4ccbc;border-radius:14px">'
        . '<tr><td style="padding:26px 30px 8px">'
        . '<a href="' . stacklight_h($site) . '" style="text-decoration:none;color:#1c1b19;font-size:18px;font-weight:700">'
        . 'stacklight<span style="color:#c23a16">.</span></a></td></tr>'
        . '<tr><td style="padding:8px 30px 30px">'
        . '<h1 style="margin:0 0 16px;font-size:26px;line-height:1.15;font-weight:600">' . stacklight_h($title) . '</h1>'
        . $bodyHtml
        . $unsubscribe
        . '</td></tr></table>'
        . '<p style="max-width:560px;margin:14px auto 0;font-size:11px;line-height:1.5;color:#8b8578;text-align:center">'
        . 'Stacklight — независимый каталог AI-инструментов. ' . stacklight_h($site) . '</p>'
        . '</td></tr></table></body></html>';
}

function stacklight_send_mail(
    string $to,
    string $subject,
    string $html,
    string $text,
    string $unsubscribeUrl = ''
): bool {
    $config = stacklight_config();
    if (filter_var($to, FILTER_VALIDATE_EMAIL) === false) {
        return false;
    }
    $from = stacklight_from_email($config);
    $fromName = (string) ($config['newsletter']['from_name'] ?? 'Stacklight');
    $entry = [
        'to' => $to,
        'subject' => $subject,
        'html' => $html,
        'text' => $text,
        'unsubscribe' => $unsubscribeUrl,
        'at' => gmdate('c'),
    ];

    if (($config['mail_transport'] ?? 'mail') === 'log') {
        $path = stacklight_data_dir($config) . DIRECTORY_SEPARATOR . 'mail.log';
        $line = json_encode($entry, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
        if ($line === false) {
            return false;
        }
        $ok = @file_put_contents($path, $line . "\n", FILE_APPEND | LOCK_EX) !== false;
        @chmod($path, 0600);
        return $ok;
    }

    $boundary = 'stacklight-' . bin2hex(random_bytes(12));
    $headers = [
        'From: ' . $fromName . ' <' . $from . '>',
        'MIME-Version: 1.0',
        'Content-Type: multipart/alternative; boundary="' . $boundary . '"',
    ];
    $reply = trim((string) $config['notify_email']);
    if ($reply !== '' && filter_var($reply, FILTER_VALIDATE_EMAIL) !== false) {
        $headers[] = 'Reply-To: ' . $reply;
    }
    if ($unsubscribeUrl !== '') {
        $headers[] = 'List-Unsubscribe: <' . $unsubscribeUrl . '>';
        $headers[] = 'List-Unsubscribe-Post: List-Unsubscribe=One-Click';
    }
    $body = '--' . $boundary . "\r\n"
        . "Content-Type: text/plain; charset=UTF-8\r\n"
        . "Content-Transfer-Encoding: 8bit\r\n\r\n"
        . $text . "\r\n"
        . '--' . $boundary . "\r\n"
        . "Content-Type: text/html; charset=UTF-8\r\n"
        . "Content-Transfer-Encoding: 8bit\r\n\r\n"
        . $html . "\r\n"
        . '--' . $boundary . "--\r\n";
    $encodedSubject = '=?UTF-8?B?' . base64_encode($subject) . '?=';
    $sent = @mail($to, $encodedSubject, $body, implode("\r\n", $headers), '-f' . $from);
    if (!$sent) {
        $path = stacklight_data_dir($config) . DIRECTORY_SEPARATOR . 'mail.log';
        $fail = json_encode(
            ['to' => $to, 'subject' => $subject, 'failed' => true, 'at' => gmdate('c')],
            JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES
        );
        if ($fail !== false) {
            @file_put_contents($path, $fail . "\n", FILE_APPEND | LOCK_EX);
            @chmod($path, 0600);
        }
    }
    return (bool) $sent;
}

function stacklight_confirmation_email(string $confirmUrl, string $unsubscribeUrl): array
{
    $subject = 'Подтвердите подписку на Stacklight';
    $text = "Здравствуйте!\n\n"
        . "Вы подписались на рассылку Stacklight — короткий дайджест об AI-инструментах, которые окупаются.\n\n"
        . "Подтвердите адрес: {$confirmUrl}\n\n"
        . "Ссылка действует 48 часов. Если вы не подписывались, просто проигнорируйте письмо.\n\n"
        . "Отписаться: {$unsubscribeUrl}\n";
    $body = '<p style="margin:0 0 14px;font-size:15px;line-height:1.65">Здравствуйте! Вы подписались на рассылку Stacklight — короткий дайджест об AI-инструментах, которые окупаются.</p>'
        . '<p style="margin:0 0 18px;font-size:15px;line-height:1.65">Осталось подтвердить адрес. Ссылка действует 48 часов.</p>'
        . '<p style="margin:0 0 20px"><a href="' . stacklight_h($confirmUrl) . '" style="display:inline-block;padding:12px 20px;border-radius:8px;background:#c23a16;color:#fff;text-decoration:none;font-weight:600">Подтвердить подписку</a></p>'
        . '<p style="margin:0;font-size:13px;line-height:1.6;color:#5f5b51">Если кнопка не открывается, скопируйте ссылку:<br>'
        . '<a href="' . stacklight_h($confirmUrl) . '" style="color:#c23a16;word-break:break-all">' . stacklight_h($confirmUrl) . '</a></p>'
        . '<p style="margin:18px 0 0;font-size:13px;line-height:1.6;color:#5f5b51">Если вы не подписывались, просто проигнорируйте письмо — адрес не будет добавлен в рассылку.</p>';
    return [$subject, stacklight_email_html('Подтвердите подписку', $body, $unsubscribeUrl, 'Осталось подтвердить адрес'), $text];
}

function stacklight_welcome_email(int $step, string $unsubscribeUrl): array
{
    $site = stacklight_site_url(stacklight_config());
    if ($step <= 1) {
        $subject = 'Добро пожаловать в Stacklight';
        $text = "Спасибо, что подтвердили подписку!\n\n"
            . "Раз в неделю — один разбор, один стек и несколько инструментов, которые действительно стоят денег. Без шума и рекламных обзоров.\n\n"
            . "Начните с подбора стека под задачу: {$site}/quiz.html\n\n"
            . "Отписаться: {$unsubscribeUrl}\n";
        $body = '<p style="margin:0 0 14px;font-size:15px;line-height:1.65">Спасибо, что подтвердили подписку.</p>'
            . '<p style="margin:0 0 14px;font-size:15px;line-height:1.65">Раз в неделю — один разбор, один стек и несколько инструментов, которые действительно стоят денег. Без шума и рекламных обзоров.</p>'
            . '<p style="margin:0 0 20px;font-size:15px;line-height:1.65">Начните с подбора стека под задачу — это пять вопросов и конкретный список инструментов.</p>'
            . '<p style="margin:0"><a href="' . stacklight_h($site . '/quiz.html') . '" style="display:inline-block;padding:12px 20px;border-radius:8px;background:#c23a16;color:#fff;text-decoration:none;font-weight:600">Подобрать стек</a></p>';
        return [$subject, stacklight_email_html('Добро пожаловать', $body, $unsubscribeUrl, 'Раз в неделю — один разбор и один стек'), $text];
    }
    if ($step === 2) {
        $subject = 'Три инструмента, которые окупаются';
        $text = "Небольшая подборка на эту неделю:\n\n"
            . "1. ChatGPT — универсальный старт: {$site}/tools/chatgpt.html\n"
            . "2. Canva — быстрые визуалы без дизайнера: {$site}/tools/canva.html\n"
            . "3. n8n — автоматизация заявок и рутины: {$site}/tools/n8n.html\n\n"
            . "Полный разбор бюджета — в гайде «AI-стек до 50 $»: {$site}/guides/ai-stek-do-50-dollarov.html\n\n"
            . "Отписаться: {$unsubscribeUrl}\n";
        $body = '<p style="margin:0 0 14px;font-size:15px;line-height:1.65">Небольшая подборка на эту неделю — три инструмента, которые чаще всего окупаются у малого бизнеса и фрилансеров.</p>'
            . '<ol style="margin:0 0 18px;padding-left:20px;font-size:15px;line-height:1.8">'
            . '<li><a href="' . stacklight_h($site . '/tools/chatgpt.html') . '" style="color:#c23a16">ChatGPT</a> — универсальный старт.</li>'
            . '<li><a href="' . stacklight_h($site . '/tools/canva.html') . '" style="color:#c23a16">Canva</a> — быстрые визуалы без дизайнера.</li>'
            . '<li><a href="' . stacklight_h($site . '/tools/n8n.html') . '" style="color:#c23a16">n8n</a> — автоматизация заявок и рутины.</li></ol>'
            . '<p style="margin:0 0 20px;font-size:15px;line-height:1.65">Полный разбор бюджета — в гайде «AI-стек до 50 $».</p>'
            . '<p style="margin:0"><a href="' . stacklight_h($site . '/guides/ai-stek-do-50-dollarov.html') . '" style="display:inline-block;padding:12px 20px;border-radius:8px;background:#c23a16;color:#fff;text-decoration:none;font-weight:600">Читать гайд</a></p>';
        return [$subject, stacklight_email_html('Три инструмента, которые окупаются', $body, $unsubscribeUrl, 'Подборка на неделю'), $text];
    }
    $subject = 'Соберите свой стек за пять минут';
    $text = "Если ещё не выбрали инструменты, начните с калькулятора: он показывает стоимость стека в рублях и белорусских рублях.\n\n"
        . "Калькулятор: {$site}/calculator.html\n"
        . "Готовые стеки: {$site}/stacks/index.html\n"
        . "Бесплатные тарифы: {$site}/free.html\n\n"
        . "Ответьте на это письмо, если нужен совет по вашему случаю.\n\n"
        . "Отписаться: {$unsubscribeUrl}\n";
    $body = '<p style="margin:0 0 14px;font-size:15px;line-height:1.65">Если ещё не выбрали инструменты, начните с калькулятора: он показывает стоимость стека и помогает сравнить варианты.</p>'
        . '<p style="margin:0 0 10px;font-size:15px;line-height:1.8">'
        . '<a href="' . stacklight_h($site . '/calculator.html') . '" style="color:#c23a16">Калькулятор стека</a><br>'
        . '<a href="' . stacklight_h($site . '/stacks/index.html') . '" style="color:#c23a16">Готовые стеки</a><br>'
        . '<a href="' . stacklight_h($site . '/free.html') . '" style="color:#c23a16">Бесплатные тарифы</a></p>'
        . '<p style="margin:18px 0 0;font-size:15px;line-height:1.65">Ответьте на это письмо, если нужен совет по вашему случаю — мы читаем ответы.</p>';
    return [$subject, stacklight_email_html('Соберите свой стек за пять минут', $body, $unsubscribeUrl, 'Калькулятор, стеки и бесплатные тарифы'), $text];
}

function stacklight_send_welcome_step(
    PDO $db,
    string $email,
    int $step,
    string $unsubscribeToken,
    string $site
): bool {
    $current = $db->prepare(
        "SELECT id FROM subscribers WHERE email = ? AND status = 'subscribed'
         AND welcome_step = ? AND unsubscribe_token = ?"
    );
    $current->execute([$email, $step - 1, $unsubscribeToken]);
    $id = $current->fetchColumn();
    $current->closeCursor();
    if ($id === false) {
        return false;
    }

    $unsubscribeUrl = $site . '/api/unsubscribe.php?token=' . rawurlencode($unsubscribeToken);
    [$subject, $html, $text] = stacklight_welcome_email($step, $unsubscribeUrl);
    if (!stacklight_send_mail($email, $subject, $html, $text, $unsubscribeUrl)) {
        return false;
    }

    $stamp = gmdate('c');
    $update = $db->prepare(
        "UPDATE subscribers SET welcome_step = ?, last_sent_at = ?, updated_at = ?
         WHERE id = ? AND status = 'subscribed' AND welcome_step = ? AND unsubscribe_token = ?"
    );
    $update->execute([$step, $stamp, $stamp, $id, $step - 1, $unsubscribeToken]);
    return true;
}

function stacklight_public_page(string $title, string $bodyHtml, int $status = 200): void
{
    http_response_code($status);
    header('Content-Type: text/html; charset=utf-8');
    header('Cache-Control: no-store, max-age=0');
    header('X-Content-Type-Options: nosniff');
    header('Referrer-Policy: no-referrer');
    header('X-Robots-Tag: noindex, nofollow');
    header("Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src 'self' data:; form-action 'self'; base-uri 'none'; frame-ancestors 'none'");
    $site = stacklight_site_url(stacklight_config());
    echo '<!doctype html><html lang="ru"><head><meta charset="utf-8">'
        . '<meta name="viewport" content="width=device-width,initial-scale=1">'
        . '<meta name="robots" content="noindex,nofollow">'
        . '<title>' . stacklight_h($title) . ' — Stacklight</title><style>'
        . ':root{--ink:#1c1b19;--muted:#5f5b51;--paper:#f2ede2;--card:#faf6ec;--line:#d4ccbc;--accent:#c23a16}'
        . '*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px;background:var(--paper);color:var(--ink);font:16px/1.6 system-ui,Segoe UI,sans-serif}'
        . '.card{max-width:560px;width:100%;background:var(--card);border:1px solid var(--line);border-radius:16px;padding:32px}'
        . '.brand{display:inline-block;margin-bottom:22px;color:var(--ink);text-decoration:none;font-weight:700;font-size:18px}'
        . '.brand span{color:var(--accent)}h1{margin:0 0 14px;font-size:28px;line-height:1.15}p{margin:0 0 14px;color:var(--muted)}'
        . 'a.button,button.button{display:inline-block;margin-top:8px;padding:11px 18px;border:0;border-radius:8px;background:var(--accent);color:#fff;text-decoration:none;font:inherit;font-weight:600;cursor:pointer}'
        . 'a{color:var(--accent)}.small{font-size:13px}</style></head><body><main class="card">'
        . '<a class="brand" href="' . stacklight_h($site) . '">stacklight<span>.</span></a>'
        . $bodyHtml
        . '<p class="small" style="margin-top:24px"><a href="' . stacklight_h($site) . '">Вернуться на сайт</a></p>'
        . '</main></body></html>';
    exit;
}

function stacklight_base32_encode(string $bytes): string
{
    $alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
    $bits = '';
    for ($i = 0, $len = strlen($bytes); $i < $len; $i++) {
        $bits .= str_pad(decbin(ord($bytes[$i])), 8, '0', STR_PAD_LEFT);
    }
    $out = '';
    for ($i = 0, $len = strlen($bits); $i < $len; $i += 5) {
        $chunk = substr($bits, $i, 5);
        $chunk = str_pad($chunk, 5, '0', STR_PAD_RIGHT);
        $out .= $alphabet[bindec($chunk)];
    }
    return $out;
}

function stacklight_base32_decode(string $secret): string
{
    $alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567';
    $secret = strtoupper(preg_replace('/[^A-Z2-7]/i', '', $secret) ?? '');
    $bits = '';
    for ($i = 0, $len = strlen($secret); $i < $len; $i++) {
        $index = strpos($alphabet, $secret[$i]);
        if ($index === false) {
            continue;
        }
        $bits .= str_pad(decbin($index), 5, '0', STR_PAD_LEFT);
    }
    $out = '';
    for ($i = 0, $len = strlen($bits); $i + 8 <= $len; $i += 8) {
        $out .= chr(bindec(substr($bits, $i, 8)));
    }
    return $out;
}

function stacklight_totp_code(string $secret, ?int $time = null): string
{
    $key = stacklight_base32_decode($secret);
    if ($key === '') {
        return '';
    }
    $counter = intdiv($time ?? time(), 30);
    $binary = pack('N', 0) . pack('N', $counter);
    $hash = hash_hmac('sha1', $binary, $key, true);
    $offset = ord($hash[19]) & 0x0f;
    $value = ((ord($hash[$offset]) & 0x7f) << 24)
        | ((ord($hash[$offset + 1]) & 0xff) << 16)
        | ((ord($hash[$offset + 2]) & 0xff) << 8)
        | (ord($hash[$offset + 3]) & 0xff);
    return str_pad((string) ($value % 1000000), 6, '0', STR_PAD_LEFT);
}

function stacklight_totp_counter(string $secret, string $code, int $window = 1): ?int
{
    $code = preg_replace('/\D/', '', $code) ?? '';
    if (strlen($code) !== 6) {
        return null;
    }
    $now = time();
    for ($offset = -$window; $offset <= $window; $offset++) {
        $counter = intdiv($now, 30) + $offset;
        $expected = stacklight_totp_code($secret, $counter * 30);
        if ($expected !== '' && hash_equals($expected, $code)) {
            return $counter;
        }
    }
    return null;
}

function stacklight_totp_verify(string $secret, string $code, int $window = 1): bool
{
    return stacklight_totp_counter($secret, $code, $window) !== null;
}

function stacklight_secret_key(array $config): string
{
    $material = trim((string) ($config['secret_key'] ?? ''));
    if ($material === '') {
        $material = trim((string) ($config['ip_salt'] ?? ''));
    }
    if ($material === '') {
        $material = stacklight_persistent_salt($config);
    }
    return hash('sha256', 'stacklight-secret-v1|' . $material, true);
}

function stacklight_secret_encrypt(string $plain, array $config): string
{
    if ($plain === '' || str_starts_with($plain, 'enc:v1:')) {
        return $plain;
    }
    $key = stacklight_secret_key($config);
    if (!function_exists('openssl_encrypt')) {
        throw new RuntimeException('TOTP encryption requires OpenSSL');
    }
    $nonce = random_bytes(12);
    $tag = '';
    $cipher = openssl_encrypt(
        $plain,
        'aes-256-gcm',
        $key,
        OPENSSL_RAW_DATA,
        $nonce,
        $tag,
        'stacklight-totp',
        16
    );
    if (!is_string($cipher) || $cipher === '' || strlen($tag) !== 16) {
        throw new RuntimeException('TOTP encryption failed');
    }
    return 'enc:v1:' . base64_encode($nonce . $tag . $cipher);
}

function stacklight_secret_decrypt(string $value, array $config): string
{
    if ($value === '' || !str_starts_with($value, 'enc:v1:')) {
        return $value;
    }
    $key = stacklight_secret_key($config);
    if ($key === '' || !function_exists('openssl_decrypt')) {
        return '';
    }
    $raw = base64_decode(substr($value, 7), true);
    if (!is_string($raw) || strlen($raw) < 29) {
        return '';
    }
    $nonce = substr($raw, 0, 12);
    $tag = substr($raw, 12, 16);
    $cipher = substr($raw, 28);
    $plain = openssl_decrypt(
        $cipher,
        'aes-256-gcm',
        $key,
        OPENSSL_RAW_DATA,
        $nonce,
        $tag,
        'stacklight-totp'
    );
    return is_string($plain) ? $plain : '';
}

function stacklight_totp_secret_get(PDO $db): string
{
    $config = stacklight_config();
    $stored = stacklight_setting_get($db, 'admin_totp_secret');
    if ($stored === '') {
        return '';
    }
    if (!str_starts_with($stored, 'enc:v1:')) {
        // Avoid overwriting a secret changed concurrently during this migration.
        $encrypted = stacklight_secret_encrypt($stored, $config);
        $stmt = $db->prepare("UPDATE settings SET value = ? WHERE key = 'admin_totp_secret' AND value = ?");
        $stmt->execute([$encrypted, $stored]);
        $stored = stacklight_setting_get($db, 'admin_totp_secret');
    }
    $secret = stacklight_secret_decrypt($stored, $config);
    if ($secret === '' || stacklight_base32_decode($secret) === '') {
        throw new RuntimeException('Stored TOTP secret is unavailable');
    }
    return $secret;
}

function stacklight_totp_secret_set(PDO $db, string $secret): void
{
    stacklight_setting_set(
        $db,
        'admin_totp_secret',
        stacklight_secret_encrypt($secret, stacklight_config())
    );
}

function stacklight_totp_secret(): string
{
    return stacklight_base32_encode(random_bytes(20));
}

function stacklight_recovery_codes(int $count = 8): array
{
    $alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
    $codes = [];
    for ($i = 0; $i < $count; $i++) {
        $raw = '';
        for ($j = 0; $j < 8; $j++) {
            $raw .= $alphabet[random_int(0, strlen($alphabet) - 1)];
        }
        $codes[] = substr($raw, 0, 4) . '-' . substr($raw, 4, 4);
    }
    return $codes;
}

function stacklight_recovery_hashes(array $codes): array
{
    $hashes = [];
    foreach ($codes as $code) {
        $hashes[] = password_hash(strtoupper(str_replace('-', '', $code)), PASSWORD_DEFAULT);
    }
    return $hashes;
}

function stacklight_recovery_verify(array $hashes, string $code): ?int
{
    $normalized = strtoupper(str_replace(['-', ' '], '', trim($code)));
    if ($normalized === '') {
        return null;
    }
    foreach ($hashes as $index => $hash) {
        if (is_string($hash) && password_verify($normalized, $hash)) {
            return (int) $index;
        }
    }
    return null;
}

// Call within a write transaction so a code can only be used by one request.
function stacklight_consume_admin_code(PDO $db, string $code, bool $allowRecovery = true): bool
{
    $secret = stacklight_totp_secret_get($db);
    if ($secret === '') {
        return false;
    }
    $counter = stacklight_totp_counter($secret, $code);
    if ($counter !== null && $counter > (int) stacklight_setting_get($db, 'admin_totp_last_counter')) {
        stacklight_setting_set($db, 'admin_totp_last_counter', (string) $counter);
        return true;
    }
    if (!$allowRecovery) {
        return false;
    }
    $hashes = json_decode(stacklight_setting_get($db, 'admin_recovery_hashes'), true);
    $index = is_array($hashes) ? stacklight_recovery_verify($hashes, $code) : null;
    if ($index === null) {
        return false;
    }
    array_splice($hashes, $index, 1);
    stacklight_setting_set($db, 'admin_recovery_hashes', json_encode($hashes, JSON_THROW_ON_ERROR));
    return true;
}

function stacklight_clear_admin_2fa(PDO $db): void
{
    stacklight_setting_delete($db, 'admin_totp_secret');
    stacklight_setting_delete($db, 'admin_recovery_hashes');
    stacklight_setting_delete($db, 'admin_totp_last_counter');
}
