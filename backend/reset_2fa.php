<?php
declare(strict_types=1);

if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}

require __DIR__ . '/lib.php';

$db = stacklight_db();
stacklight_setting_delete($db, 'admin_totp_secret');
stacklight_setting_delete($db, 'admin_recovery_hashes');
echo '2FA disabled for the admin panel.' . PHP_EOL;
