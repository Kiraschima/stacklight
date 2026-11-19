<?php
declare(strict_types=1);

/**
 * Пример конфигурации Stacklight API.
 *
 * Скопируйте файл в stacklight-config.php рядом с public_html (рекомендуется)
 * или в api/config.php и заполните значения. Оба настоящих файла исключены
 * из git и закрыты от веб-доступа через .htaccess.
 *
 * admin_token: случайная строка не короче 24 символов. Можно указать
 * password_hash('...', PASSWORD_DEFAULT) — тогда сработает password_verify().
 * Сгенерировать: php -r "echo bin2hex(random_bytes(24)), PHP_EOL;"
 */
return [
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
