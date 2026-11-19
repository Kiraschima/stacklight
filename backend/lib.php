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

function stacklight_config(): array
{
    static $config = null;
    if (is_array($config)) {
        return $config;
    }

    $defaults = [
        'admin_token' => '',
        'ip_salt' => '',
        'data_dir' => '',
        'notify_email' => '',
        'from_email' => '',
        'telegram_bot_token' => '',
        'telegram_chat_id' => '',
        'trust_proxy' => false,
        'rate_limits' => [
            'subscribe' => [5, 600],
            'lead' => [3, 3600],
            'contact' => [5, 3600],
            'admin_login' => [5, 900],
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
    $config['data_dir'] = trim((string) $config['data_dir']);
    $config['notify_email'] = trim((string) $config['notify_email']);
    $config['from_email'] = trim((string) $config['from_email']);
    $config['telegram_bot_token'] = trim((string) $config['telegram_bot_token']);
    $config['telegram_chat_id'] = trim((string) $config['telegram_chat_id']);
    $config['trust_proxy'] = filter_var($config['trust_proxy'], FILTER_VALIDATE_BOOLEAN);
    if (!is_array($config['rate_limits'])) {
        $config['rate_limits'] = $defaults['rate_limits'];
    }

    return $config;
}

function stacklight_is_https(): bool
{
    $https = strtolower((string) ($_SERVER['HTTPS'] ?? ''));
    if ($https !== '' && $https !== 'off' && $https !== '0') {
        return true;
    }
    $config = stacklight_config();
    if ($config['trust_proxy']) {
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

    $candidates = [];
    $configured = trim((string) $config['data_dir']);
    if ($configured !== '') {
        $candidates[] = $configured;
    }
    $candidates[] = dirname(__DIR__, 2) . DIRECTORY_SEPARATOR . 'stacklight-data';
    $candidates[] = __DIR__ . DIRECTORY_SEPARATOR . 'data';

    foreach ($candidates as $candidate) {
        $candidate = rtrim($candidate, DIRECTORY_SEPARATOR);
        if (!is_dir($candidate)) {
            @mkdir($candidate, 0700, true);
        }
        if (!is_dir($candidate) || !is_writable($candidate)) {
            continue;
        }
        $deny = $candidate . DIRECTORY_SEPARATOR . '.htaccess';
        if (!is_file($deny)) {
            @file_put_contents(
                $deny,
                "<IfModule mod_authz_core.c>\n  Require all denied\n</IfModule>\n"
                . "<IfModule !mod_authz_core.c>\n  Deny from all\n</IfModule>\n",
                LOCK_EX
            );
        }
        $dir = $candidate;
        return $dir;
    }

    throw new RuntimeException('Data directory is not writable');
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
    $db->exec('PRAGMA journal_mode = WAL');
    $db->exec('PRAGMA busy_timeout = 5000');
    $db->exec('PRAGMA foreign_keys = ON');
    stacklight_migrate($db);

    return $db;
}

function stacklight_migrate(PDO $db): void
{
    $version = (int) $db->query('PRAGMA user_version')->fetchColumn();
    if ($version >= 1) {
        return;
    }

    $db->exec('BEGIN IMMEDIATE');
    try {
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
        $db->exec('PRAGMA user_version = 1');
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
    ini_set('display_errors', '0');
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

function stacklight_check_origin(): void
{
    $origin = trim((string) ($_SERVER['HTTP_ORIGIN'] ?? ''));
    if ($origin === '') {
        $fetchSite = strtolower(trim((string) ($_SERVER['HTTP_SEC_FETCH_SITE'] ?? '')));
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
    $requestHost = stacklight_host_only((string) ($_SERVER['HTTP_HOST'] ?? ''));
    if ($originHost === '' || $requestHost === '' || !hash_equals($requestHost, $originHost)) {
        stacklight_fail(403, 'cross_origin', 'Запрос с другого сайта отклонён.');
    }
}

function stacklight_json_body(): array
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

    stacklight_check_origin();

    $data = json_decode((string) $raw, true, 8);
    if (!is_array($data)) {
        stacklight_fail(400, 'invalid_json', 'Некорректный JSON.');
    }

    return $data;
}

function stacklight_client_ip(): string
{
    $remote = trim((string) ($_SERVER['REMOTE_ADDR'] ?? ''));
    $config = stacklight_config();
    if ($config['trust_proxy']) {
        $forwarded = trim((string) ($_SERVER['HTTP_X_FORWARDED_FOR'] ?? ''));
        if ($forwarded !== '') {
            $first = trim(explode(',', $forwarded)[0]);
            if (filter_var($first, FILTER_VALIDATE_IP) !== false) {
                $remote = $first;
            }
        }
    }
    return $remote !== '' ? $remote : 'unknown';
}

function stacklight_ip_hash(string $ip): string
{
    $config = stacklight_config();
    $salt = trim((string) $config['ip_salt']);
    if ($salt === '') {
        $file = stacklight_data_dir($config) . DIRECTORY_SEPARATOR . 'ip-salt';
        if (is_file($file)) {
            $salt = trim((string) file_get_contents($file));
        }
        if ($salt === '') {
            $salt = bin2hex(random_bytes(32));
            @file_put_contents($file, $salt, LOCK_EX);
            @chmod($file, 0600);
        }
    }
    return hash('sha256', $salt . '|' . $ip);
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
