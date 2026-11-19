<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

header('Cache-Control: no-store, max-age=0');
header('X-Robots-Tag: noindex, nofollow');

$dbOk = false;
try {
    $db = stacklight_db();
    $db->query('SELECT 1');
    $dbOk = true;
} catch (Throwable $e) {
    $dbOk = false;
}

$writable = false;
try {
    $writable = is_writable(stacklight_data_dir(stacklight_config()));
} catch (Throwable $e) {
    $writable = false;
}

$ok = $dbOk && $writable;
stacklight_json($ok ? 200 : 503, [
    'ok' => $ok,
    'service' => 'stacklight-api',
    'db' => $dbOk,
    'writable' => $writable,
    'time' => gmdate('c'),
]);
