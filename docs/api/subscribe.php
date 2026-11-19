<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

stacklight_handle(static function (): void {
    $config = stacklight_config();
    $data = stacklight_json_body();

    if (stacklight_is_spam($data)) {
        stacklight_json(200, [
            'ok' => true,
            'status' => 'ignored',
            'message' => 'Спасибо! Проверьте почту.',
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
    $doubleOptIn = (bool) $config['newsletter']['double_opt_in'];
    $site = stacklight_site_url($config);

    $stmt = $db->prepare('SELECT * FROM subscribers WHERE email = ?');
    $stmt->execute([$email]);
    $existing = $stmt->fetch();

    if ($existing && (string) $existing['status'] === 'subscribed') {
        $stmt = $db->prepare(
            'UPDATE subscribers SET source = ?, page = ?, updated_at = ? WHERE id = ?'
        );
        $stmt->execute([$source, $meta['page'], $now, (int) $existing['id']]);
        stacklight_json(200, [
            'ok' => true,
            'status' => 'subscribed',
            'message' => 'Вы уже подписаны на рассылку Stacklight.',
        ]);
    }

    $confirmToken = stacklight_token();
    $unsubscribeToken = stacklight_token();
    $confirmExpires = gmdate('c', time() + 172800);
    $confirmHash = stacklight_token_hash($confirmToken);

    if ($existing) {
        $stmt = $db->prepare(
            'UPDATE subscribers
             SET source = ?, page = ?, status = \'pending\', confirm_hash = ?,
                 confirm_expires_at = ?, unsubscribe_token = ?, confirmed_at = \'\',
                 welcome_step = 0, last_sent_at = \'\', updated_at = ?
             WHERE id = ?'
        );
        $stmt->execute([
            $source,
            $meta['page'],
            $confirmHash,
            $confirmExpires,
            $unsubscribeToken,
            $now,
            (int) $existing['id'],
        ]);
        $subscriberId = (int) $existing['id'];
    } else {
        $stmt = $db->prepare(
            'INSERT INTO subscribers
                (email, source, page, status, confirm_hash, confirm_expires_at,
                 unsubscribe_token, welcome_step, ip_hash, user_agent, created_at, updated_at)
             VALUES (?, ?, ?, \'pending\', ?, ?, ?, 0, ?, ?, ?, ?)'
        );
        $stmt->execute([
            $email,
            $source,
            $meta['page'],
            $confirmHash,
            $confirmExpires,
            $unsubscribeToken,
            $meta['ip_hash'],
            $meta['user_agent'],
            $now,
            $now,
        ]);
        $subscriberId = (int) $db->lastInsertId();
    }

    $unsubscribeUrl = $site . '/api/unsubscribe.php?token=' . rawurlencode($unsubscribeToken);

    if ($doubleOptIn) {
        $confirmUrl = $site . '/api/confirm.php?token=' . rawurlencode($confirmToken);
        [$subject, $html, $text] = stacklight_confirmation_email($confirmUrl, $unsubscribeUrl);
        if (!stacklight_send_mail($email, $subject, $html, $text, $unsubscribeUrl)) {
            stacklight_notify(
                'Stacklight: не удалось отправить подтверждение подписки',
                "Email: {$email}\nID: {$subscriberId}\nИсточник: {$source}\nПроверьте mail_transport, from_email и почтовый сервер."
            );
            stacklight_fail(
                503,
                'mail_failed',
                'Не удалось отправить письмо с подтверждением. Попробуйте позже.'
            );
        }

        stacklight_json(200, [
            'ok' => true,
            'status' => 'pending',
            'message' => 'Проверьте почту: мы отправили письмо для подтверждения подписки.',
        ]);
    }

    $stmt = $db->prepare(
        'UPDATE subscribers
         SET status = \'subscribed\', confirmed_at = ?, confirm_hash = \'\',
             confirm_expires_at = \'\', welcome_step = 1, last_sent_at = ?, updated_at = ?
         WHERE id = ?'
    );
    $stmt->execute([$now, $now, $now, $subscriberId]);

    [$subject, $html, $text] = stacklight_welcome_email(1, $unsubscribeUrl);
    stacklight_send_mail($email, $subject, $html, $text, $unsubscribeUrl);
    stacklight_notify(
        'Stacklight: новая подписка',
        "Email: {$email}\nИсточник: {$source}\nСтраница: {$meta['page']}\nДата: {$now}"
    );

    stacklight_json(200, [
        'ok' => true,
        'status' => 'subscribed',
        'message' => 'Спасибо! Подписка оформлена.',
    ]);
});
