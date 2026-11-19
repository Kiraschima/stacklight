<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$token = trim((string) ($_GET['token'] ?? ''));

if ($token === '' || strlen($token) > 128) {
    stacklight_public_page(
        'Ссылка недействительна',
        '<h1>Ссылка недействительна</h1>'
        . '<p>В письме нет корректного кода подтверждения. Запросите новое письмо на сайте.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '/newsletter/index.html">К рассылке</a>',
        400
    );
}

$db = stacklight_db();
$stmt = $db->prepare('SELECT * FROM subscribers WHERE confirm_hash = ? LIMIT 1');
$stmt->execute([stacklight_token_hash($token)]);
$subscriber = $stmt->fetch();

if (!$subscriber) {
    stacklight_public_page(
        'Ссылка недействительна',
        '<h1>Ссылка недействительна</h1>'
        . '<p>Возможно, вы уже подтвердили подписку или запросили новое письмо. '
        . 'Попробуйте подписаться ещё раз — мы отправим свежую ссылку.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '/newsletter/index.html">Подписаться заново</a>',
        400
    );
}

$status = (string) $subscriber['status'];
if ($status === 'subscribed') {
    stacklight_public_page(
        'Подписка уже подтверждена',
        '<h1>Подписка уже подтверждена</h1>'
        . '<p>Этот адрес уже получает письма Stacklight. Ничего делать не нужно.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '">На сайт</a>',
        200
    );
}

if ($status === 'unsubscribed') {
    stacklight_public_page(
        'Ссылка больше не действует',
        '<h1>Ссылка больше не действует</h1>'
        . '<p>Адрес был отписан от рассылки. Если это ошибка, подпишитесь заново — придёт новое письмо.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '/newsletter/index.html">Подписаться</a>',
        410
    );
}

$expires = trim((string) ($subscriber['confirm_expires_at'] ?? ''));
if ($expires !== '' && strtotime($expires) !== false && strtotime($expires) < time()) {
    stacklight_public_page(
        'Срок ссылки истёк',
        '<h1>Срок ссылки истёк</h1>'
        . '<p>Ссылка действует 48 часов. Запросите новое письмо — это займёт полминуты.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '/newsletter/index.html">Получить новую ссылку</a>',
        410
    );
}

$now = gmdate('c');
$stmt = $db->prepare(
    'UPDATE subscribers
     SET status = \'subscribed\', confirmed_at = ?, confirm_expires_at = \'\',
         welcome_step = 1, last_sent_at = ?, updated_at = ?
     WHERE id = ?'
);
$stmt->execute([$now, $now, $now, (int) $subscriber['id']]);

$site = stacklight_site_url($config);
$unsubscribeToken = (string) ($subscriber['unsubscribe_token'] ?? '');
$unsubscribeUrl = $site . '/api/unsubscribe.php?token=' . rawurlencode($unsubscribeToken);

[$subject, $html, $text] = stacklight_welcome_email(1, $unsubscribeUrl);
stacklight_send_mail((string) $subscriber['email'], $subject, $html, $text, $unsubscribeUrl);
stacklight_notify(
    'Stacklight: подписка подтверждена',
    "Email: {$subscriber['email']}\nИсточник: {$subscriber['source']}\nСтраница: {$subscriber['page']}\nДата: {$now}"
);

stacklight_public_page(
    'Подписка подтверждена',
    '<h1>Готово, подписка подтверждена</h1>'
    . '<p>Теперь вы будете получать короткий дайджест Stacklight. Первое письмо уже летит на '
    . stacklight_h((string) $subscriber['email']) . '.</p>'
    . '<p>Пока можно подобрать стек под свою задачу — это пять вопросов и конкретный список инструментов.</p>'
    . '<a class="button" href="' . stacklight_h($site . '/quiz.html') . '">Подобрать стек</a>',
    200
);
