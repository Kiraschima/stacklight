<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$isCli = stacklight_is_cli();
$key = trim((string) ($_SERVER['HTTP_X_BACKUP_KEY'] ?? ''));
$expected = (string) $config['backup_key'];

if (!$isCli) {
    header('Cache-Control: no-store, max-age=0');
    header('X-Content-Type-Options: nosniff');
    if ($expected === '') {
        http_response_code(404);
        header('Content-Type: text/plain; charset=utf-8');
        echo 'Not found';
        exit;
    }
    if ($key === '' || !hash_equals($expected, $key)) {
        http_response_code(403);
        header('Content-Type: text/plain; charset=utf-8');
        echo 'Forbidden';
        exit;
    }
}

$db = stacklight_db();
$target = null;
foreach ($argv ?? [] as $argument) {
    if (strpos((string) $argument, '--out=') === 0) {
        $target = substr((string) $argument, 6);
    }
}
if ($isCli && $target === null) {
    $target = stacklight_data_dir($config) . DIRECTORY_SEPARATOR
        . 'stacklight-' . gmdate('Ymd-His') . '.sqlite';
}
$isTemp = !$isCli;
if ($isTemp) {
    $target = stacklight_data_dir($config) . DIRECTORY_SEPARATOR
        . 'backup-' . bin2hex(random_bytes(8)) . '.sqlite';
}

$file = @fopen((string) $target, 'x+b');
if ($file === false) {
    if ($isCli) {
        fwrite(STDERR, 'Backup destination already exists or is not writable' . PHP_EOL);
        exit(1);
    }
    http_response_code(500);
    header('Content-Type: text/plain; charset=utf-8');
    exit('Backup failed');
}
@chmod((string) $target, 0600);
fclose($file);
if ($isTemp) {
    register_shutdown_function(static function () use ($target): void {
        @unlink((string) $target);
    });
}
try {
    $db->exec('VACUUM INTO ' . $db->quote((string) $target));
} catch (Throwable $e) {
    @unlink((string) $target);
    if ($isCli) {
        fwrite(STDERR, 'Backup failed: ' . $e->getMessage() . PHP_EOL);
        exit(1);
    }
    http_response_code(500);
    header('Content-Type: text/plain; charset=utf-8');
    echo 'Backup failed';
    exit;
}

if (!is_file((string) $target) || filesize((string) $target) < 512) {
    @unlink((string) $target);
    if ($isCli) {
        fwrite(STDERR, 'Backup failed: empty file' . PHP_EOL);
        exit(1);
    }
    http_response_code(500);
    header('Content-Type: text/plain; charset=utf-8');
    echo 'Backup failed';
    exit;
}

if ($isCli) {
    echo (string) $target . PHP_EOL;
    exit;
}

$name = 'stacklight-' . gmdate('Ymd-His') . '.sqlite';
header('Content-Type: application/vnd.sqlite3');
header('Content-Disposition: attachment; filename="' . $name . '"');
header('Content-Length: ' . filesize((string) $target));
readfile((string) $target);
exit;
