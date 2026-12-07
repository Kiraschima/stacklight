<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$submitted = $_GET['token'] ?? $_POST['token'] ?? '';
$token = is_string($submitted) ? trim($submitted) : '';
$isPost = strtoupper((string) ($_SERVER['REQUEST_METHOD'] ?? 'GET')) === 'POST';
$oneClick = $isPost && (
    ($_POST['action'] ?? '') === 'unsubscribe'
    || ($_POST['List-Unsubscribe'] ?? '') === 'One-Click'
);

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

// GET must not change state: mail scanners and link previews open every link.
// RFC 8058 one-click clients send POST with List-Unsubscribe=One-Click.
if (!$oneClick) {
    stacklight_public_page(
        'Подтвердите отписку',
        '<h1>Отписаться от рассылки?</h1>'
        . '<p>Адрес ' . stacklight_h((string) $subscriber['email']) . ' больше не будет получать письма Stacklight.</p>'
        . '<form method="post" action="unsubscribe.php">'
        . '<input type="hidden" name="token" value="' . stacklight_h($token) . '">'
        . '<input type="hidden" name="action" value="unsubscribe">'
        . '<button class="button" type="submit">Да, отписаться</button></form>'
        . '<p style="margin-top:16px"><a href="' . stacklight_h(stacklight_site_url($config)) . '">Оставить подписку</a></p>',
        200
    );
}

$now = gmdate('c');
$stmt = $db->prepare(
    'UPDATE subscribers
     SET status = \'unsubscribed\', confirm_hash = \'\', confirm_expires_at = \'\',
         welcome_step = 0, updated_at = ?
     WHERE id = ? AND unsubscribe_token = ?'
);
$stmt->execute([$now, (int) $subscriber['id'], $token]);
if ($stmt->rowCount() !== 1) {
    stacklight_public_page(
        'Ссылка больше не действует',
        '<h1>Ссылка больше не действует</h1><p>Используйте ссылку из последнего письма.</p>',
        409
    );
}

$site = stacklight_site_url($config);
stacklight_public_page(
    'Вы отписаны',
    '<h1>Вы отписаны от рассылки</h1>'
    . '<p>Адрес ' . stacklight_h((string) $subscriber['email']) . ' больше не будет получать письма Stacklight.</p>'
    . '<p>Если передумаете — подписка займёт полминуты и снова потребует подтверждения.</p>'
    . '<a class="button" href="' . stacklight_h($site . '/newsletter/index.html') . '">Подписаться снова</a>',
    200
);
