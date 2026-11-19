<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

stacklight_handle(static function (): void {
    $config = stacklight_config();
    $data = stacklight_json_body();

    if (stacklight_is_spam($data)) {
        stacklight_json(200, [
            'ok' => true,
            'message' => 'Сообщение отправлено. Ответим в течение двух рабочих дней.',
        ]);
    }

    $db = stacklight_db();
    stacklight_check_rate($config, $db, 'contact');

    $name = stacklight_required($data, 'name', 'Имя', 120);
    $email = stacklight_email($data['email'] ?? '');
    $topic = stacklight_text($data['topic'] ?? '', 100);
    $message = stacklight_required($data, 'message', 'Сообщение', 5000);
    $meta = stacklight_client_meta($data);

    if (stacklight_too_many_links($message)) {
        stacklight_fail(422, 'too_many_links', 'Слишком много ссылок в сообщении.');
    }

    $now = gmdate('c');
    $stmt = $db->prepare(
        'INSERT INTO messages (name, email, topic, message, page, status, ip_hash, user_agent, created_at)
         VALUES (?, ?, ?, ?, ?, \'new\', ?, ?, ?)'
    );
    $stmt->execute([
        $name,
        $email,
        $topic,
        $message,
        $meta['page'],
        $meta['ip_hash'],
        $meta['user_agent'],
        $now,
    ]);
    $messageId = (int) $db->lastInsertId();

    $body = "ID: {$messageId}\nИмя: {$name}\nEmail: {$email}\nТема: {$topic}\n"
        . "Сообщение: {$message}\nСтраница: {$meta['page']}\nВремя: {$now}";
    stacklight_notify('Stacklight: сообщение с сайта', $body);

    stacklight_json(200, [
        'ok' => true,
        'id' => $messageId,
        'message' => 'Сообщение отправлено. Ответим в течение двух рабочих дней.',
    ]);
});
