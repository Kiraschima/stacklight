<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$token = trim((string) ($_GET['token'] ?? $_POST['token'] ?? ''));

if ($token === '' || strlen($token) > 128) {
    stacklight_public_page(
        'Ссылка недействительна',
        '<h1>Ссылка недействительна</h1>'
        . '<p>В ссылке нет корректного кода отписки. Если вы хотите отписаться, ответьте на любое письмо — мы поможем.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '">На сайт</a>',
        400
    );
}

$db = stacklight_db();
$stmt = $db->prepare('SELECT * FROM subscribers WHERE unsubscribe_token = ? LIMIT 1');
$stmt->execute([$token]);
$subscriber = $stmt->fetch();

if (!$subscriber) {
    $contactEmail = (string) ($config['contactEmail'] ?? 'hello@stacklight.by');
    stacklight_public_page(
        'Ссылка недействительна',
        '<h1>Ссылка недействительна</h1>'
        . '<p>Возможно, ссылка устарела. Напишите на '
        . '<a href="mailto:' . stacklight_h($contactEmail) . '">'
        . stacklight_h($contactEmail) . '</a>, и мы отпишем адрес вручную.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '">На сайт</a>',
        400
    );
}

$now = gmdate('c');
$stmt = $db->prepare(
    'UPDATE subscribers
     SET status = \'unsubscribed\', confirm_hash = \'\', confirm_expires_at = \'\',
         welcome_step = 0, updated_at = ?
     WHERE id = ?'
);
$stmt->execute([$now, (int) $subscriber['id']]);

$site = stacklight_site_url($config);
stacklight_public_page(
    'Вы отписаны',
    '<h1>Вы отписаны от рассылки</h1>'
    . '<p>Адрес ' . stacklight_h((string) $subscriber['email']) . ' больше не будет получать письма Stacklight. '
    . 'Это происходит сразу, без «подтвердите отписку».</p>'
    . '<p>Если передумаете — подписка займёт полминуты и снова потребует подтверждения.</p>'
    . '<a class="button" href="' . stacklight_h($site . '/newsletter/index.html') . '">Подписаться снова</a>',
    200
);
