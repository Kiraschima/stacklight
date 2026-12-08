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

    $confirmToken = stacklight_token();
    $unsubscribeToken = stacklight_token();
    $status = $doubleOptIn ? 'pending' : 'subscribed';
    $confirmHash = $doubleOptIn ? stacklight_token_hash($confirmToken) : '';
    $confirmExpires = $doubleOptIn ? gmdate('c', time() + 172800) : '';
    $confirmedAt = $doubleOptIn ? '' : $now;

    $stmt = $db->prepare(
        'INSERT INTO subscribers
            (email, source, page, status, confirm_hash, confirm_expires_at, unsubscribe_token,
             confirmed_at, welcome_step, last_sent_at, ip_hash, user_agent, created_at, updated_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, \'\', ?, ?, ?, ?)
         ON CONFLICT(email) DO UPDATE SET
            source = excluded.source, page = excluded.page, status = excluded.status,
            confirm_hash = excluded.confirm_hash, confirm_expires_at = excluded.confirm_expires_at,
            unsubscribe_token = excluded.unsubscribe_token, confirmed_at = excluded.confirmed_at,
            welcome_step = excluded.welcome_step, last_sent_at = excluded.last_sent_at,
            ip_hash = excluded.ip_hash, user_agent = excluded.user_agent, updated_at = excluded.updated_at
         WHERE subscribers.status <> \'subscribed\'
           AND (excluded.status = \'subscribed\' OR subscribers.status <> \'pending\' OR subscribers.updated_at <= ?)'
    );
    $params = [
        $email, $source, $meta['page'], $status, $confirmHash, $confirmExpires, $unsubscribeToken,
        $confirmedAt, $meta['ip_hash'], $meta['user_agent'], $now, $now,
        gmdate('c', time() - 600),
    ];
    $accepted = stacklight_write_transaction($db, static function () use ($db, $stmt, $params, $doubleOptIn, $now): bool {
        $stmt->execute($params);
        $changed = $stmt->rowCount() === 1;
        if ($changed && !$doubleOptIn) {
            stacklight_increment_metric($db, 'signup_confirmed', substr($now, 0, 10));
        }
        return $changed;
    });

    $message = $doubleOptIn
        ? 'Спасибо! Если адрес ещё не подтверждён, мы отправили письмо — проверьте почту.'
        : 'Спасибо! Подписка оформлена.';
    if (!$accepted) {
        stacklight_json(200, [
            'ok' => true,
            'status' => $status,
            'message' => $message,
        ]);
    }

    $unsubscribeUrl = $site . '/api/unsubscribe.php?token=' . rawurlencode($unsubscribeToken);

    if ($doubleOptIn) {
        $confirmUrl = $site . '/api/confirm.php?token=' . rawurlencode($confirmToken);
        [$subject, $html, $text] = stacklight_confirmation_email($confirmUrl, $unsubscribeUrl);
        if (!stacklight_send_mail($email, $subject, $html, $text, $unsubscribeUrl)) {
            $retry = $db->prepare("UPDATE subscribers SET updated_at = ? WHERE confirm_hash = ? AND status = 'pending'");
            $retry->execute([gmdate('c', time() - 600), $confirmHash]);
            stacklight_notify(
                'Stacklight: не удалось отправить подтверждение подписки',
                "Email: {$email}\nИсточник: {$source}\nПроверьте mail_transport, from_email и почтовый сервер."
            );
            stacklight_fail(
                503,
                'mail_failed',
                'Не удалось отправить письмо с подтверждением. Попробуйте позже.'
            );
        }

    } else {
        stacklight_send_welcome_step($db, $email, 1, $unsubscribeToken, $site);
        stacklight_notify(
            'Stacklight: новая подписка',
            "Email: {$email}\nИсточник: {$source}\nСтраница: {$meta['page']}\nДата: {$now}"
        );
    }

    stacklight_json(200, [
        'ok' => true,
        'status' => $status,
        'message' => $message,
    ]);
});
