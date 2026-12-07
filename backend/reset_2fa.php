<?php
declare(strict_types=1);

if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

require __DIR__ . '/lib.php';

$db = stacklight_db();
stacklight_write_transaction($db, static fn () => stacklight_clear_admin_2fa($db));
echo '2FA disabled for the admin panel.' . PHP_EOL;
