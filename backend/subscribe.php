<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

stacklight_handle(static function (): void {
    $config = stacklight_config();
    $data = stacklight_json_body();

    if (stacklight_is_spam($data)) {
        stacklight_json(200, [
            'ok' => true,
            'message' => 'Спасибо! Подписка сохранена.',
        ]);
    }

    $db = stacklight_db();
    stacklight_check_rate($config, $db, 'subscribe');
    $email = stacklight_email($data['email'] ?? '');
    $meta = stacklight_client_meta($data);
    $source = stacklight_text($data['source'] ?? 'site', 60);
    if ($source === '') {
        $source = 'site';
    }
    $now = gmdate('c');

    $stmt = $db->prepare('SELECT id, status FROM subscribers WHERE email = ?');
    $stmt->execute([$email]);
    $existing = $stmt->fetch();

    if ($existing) {
        $stmt = $db->prepare(
            'UPDATE subscribers
             SET source = ?, page = ?, status = \'subscribed\', updated_at = ?
             WHERE id = ?'
        );
        $stmt->execute([$source, $meta['page'], $now, (int) $existing['id']]);
    } else {
        $stmt = $db->prepare(
            'INSERT INTO subscribers (email, source, page, status, ip_hash, user_agent, created_at, updated_at)
             VALUES (?, ?, ?, \'subscribed\', ?, ?, ?, ?)'
        );
        $stmt->execute([
            $email,
            $source,
            $meta['page'],
            $meta['ip_hash'],
            $meta['user_agent'],
            $now,
            $now,
        ]);

        stacklight_notify(
            'Stacklight: новая подписка',
            "Email: {$email}\nИсточник: {$source}\nСтраница: {$meta['page']}\nВремя: {$now}"
        );
    }

    stacklight_json(200, [
        'ok' => true,
        'message' => 'Спасибо! Подписка сохранена.',
    ]);
});
