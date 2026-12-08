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
    // Отдельный ключ для шифрования TOTP-секрета в SQLite. Если пусто,
    // используется ip_salt или сгенерированный ip-salt. Меняйте только
    // вместе с перевыпуском 2FA.
    'secret_key' => '',
    // Абсолютный путь вне public_html. Пустое значение использует соседний stacklight-data/.
    'data_dir' => '',
    'notify_email' => '',
    'from_email' => '',
    'telegram_bot_token' => '',
    'telegram_chat_id' => '',
    // Доверять X-Forwarded-* разрешено только в сочетании с точным списком
    // IP прокси. Пустой список означает «не доверять никому».
    'trust_proxy' => false,
    'trusted_proxies' => [],

    // mail: PHP mail() через почтовый сервер хостинга.
    // log: письма пишутся в stacklight-data/mail.log (только для локальных тестов).
    'mail_transport' => 'mail',

    // Рассылка: двойное подтверждение, приветственная серия и ссылки в письмах.
    // site_url обязателен для production: из него строятся ссылки в письмах,
    // иначе API откажется отправлять письма с чужим Host.
    'newsletter' => [
        'double_opt_in' => true,
        'welcome_sequence' => true,
        'site_url' => 'https://stacklight.by',
        'from_name' => 'Stacklight',
    ],

    // Случайные строки для резервного копирования и веб-запуска cron.
    // backup_key: заголовок X-Backup-Key в GET /api/backup.php отдаёт снимок SQLite.
    // cron_key: заголовок X-Cron-Key в GET /api/cron.php запускает серию писем.
    // Ключи в URL не принимаются: они попадают в логи и историю shell.
    // Если пусто — соответствующий веб-доступ закрыт; CLI работает всегда.
    'backup_key' => '',
    'cron_key' => '',

    'rate_limits' => [
        'subscribe' => [5, 600],
        'lead' => [3, 3600],
        'contact' => [5, 3600],
        'metrics' => [60, 600],
        'admin_login' => [5, 900],
        'admin_2fa' => [8, 900],
    ],
];
