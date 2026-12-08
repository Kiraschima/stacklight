<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$method = strtoupper((string) ($_SERVER['REQUEST_METHOD'] ?? 'GET'));
if (!in_array($method, ['GET', 'HEAD', 'POST'], true)) {
    header('Allow: GET, HEAD, POST');
    stacklight_fail(405, 'method_not_allowed', 'Метод запроса не поддерживается.');
}
$submitted = $method === 'POST' ? ($_POST['token'] ?? '') : ($_GET['token'] ?? '');
$token = is_string($submitted) ? trim($submitted) : '';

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
$tokenHash = stacklight_token_hash($token);
$stmt = $db->prepare('SELECT * FROM subscribers WHERE confirm_hash = ? LIMIT 1');
$stmt->execute([$tokenHash]);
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

$expires = strtotime((string) ($subscriber['confirm_expires_at'] ?? ''));
if ($expires === false || $expires <= time()) {
    stacklight_public_page(
        'Срок ссылки истёк',
        '<h1>Срок ссылки истёк</h1>'
        . '<p>Ссылка действует 48 часов. Запросите новое письмо — это займёт полминуты.</p>'
        . '<a class="button" href="' . stacklight_h(stacklight_site_url($config)) . '/newsletter/index.html">Получить новую ссылку</a>',
        410
    );
}

if ($method !== 'POST') {
    stacklight_public_page(
        'Подтвердите подписку',
        '<h1>Подтвердите подписку</h1>'
        . '<p>Нажмите кнопку, чтобы начать получать дайджест Stacklight.</p>'
        . '<form method="post" action="confirm.php">'
        . '<input type="hidden" name="token" value="' . stacklight_h($token) . '">'
        . '<button class="button" type="submit">Подтвердить подписку</button></form>'
    );
}

$now = gmdate('c');
$stmt = $db->prepare(
    'UPDATE subscribers
     SET status = \'subscribed\', confirmed_at = ?, confirm_expires_at = \'\',
         welcome_step = 0, last_sent_at = \'\', updated_at = ?
     WHERE id = ? AND status = \'pending\' AND confirm_hash = ? AND confirm_expires_at = ?'
);
$confirmed = stacklight_write_transaction($db, static function () use ($db, $stmt, $now, $subscriber, $tokenHash): bool {
    $stmt->execute([$now, $now, (int) $subscriber['id'], $tokenHash, $subscriber['confirm_expires_at']]);
    if ($stmt->rowCount() !== 1) {
        return false;
    }
    stacklight_increment_metric($db, 'signup_confirmed', substr($now, 0, 10));
    return true;
});
if (!$confirmed) {
    stacklight_public_page(
        'Ссылка больше не действует',
        '<h1>Ссылка больше не действует</h1><p>Статус подписки уже изменился.</p>',
        409
    );
}

$site = stacklight_site_url($config);
$unsubscribeToken = (string) ($subscriber['unsubscribe_token'] ?? '');
stacklight_send_welcome_step($db, (string) $subscriber['email'], 1, $unsubscribeToken, $site);
stacklight_notify(
    'Stacklight: подписка подтверждена',
    "Email: {$subscriber['email']}\nИсточник: {$subscriber['source']}\nСтраница: {$subscriber['page']}\nДата: {$now}"
);

stacklight_public_page(
    'Подписка подтверждена',
    '<h1>Готово, подписка подтверждена</h1>'
    . '<p>Теперь вы будете получать короткий дайджест Stacklight на '
    . stacklight_h((string) $subscriber['email']) . '.</p>'
    . '<p>Пока можно подобрать стек под свою задачу — это пять вопросов и конкретный список инструментов.</p>'
    . '<a class="button" href="' . stacklight_h($site . '/quiz.html') . '">Подобрать стек</a>',
    200
);
