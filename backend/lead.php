<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

stacklight_handle(static function (): void {
    $config = stacklight_config();
    $data = stacklight_json_body();

    if (stacklight_is_spam($data)) {
        stacklight_json(200, [
            'ok' => true,
            'message' => 'Заявка отправлена. Свяжемся в течение рабочего дня.',
        ]);
    }

    $db = stacklight_db();
    stacklight_check_rate($config, $db, 'lead');

    $consent = filter_var($data['consent'] ?? false, FILTER_VALIDATE_BOOLEAN);
    if (!$consent) {
        stacklight_fail(422, 'consent_required', 'Нужно согласие на обработку данных.');
    }

    $name = stacklight_required($data, 'name', 'Имя', 120);
    $contact = stacklight_required($data, 'contact', 'Контакт', 200);
    $task = stacklight_text($data['task'] ?? '', 200);
    $budget = stacklight_text($data['budget'] ?? '', 100);
    $timeline = stacklight_text($data['timeline'] ?? '', 100);
    $message = stacklight_text($data['message'] ?? '', 5000);
    $meta = stacklight_client_meta($data);

    if (stacklight_too_many_links($message)) {
        stacklight_fail(422, 'too_many_links', 'Слишком много ссылок в сообщении.');
    }

    $now = gmdate('c');
    $stmt = $db->prepare(
        'INSERT INTO leads (name, contact, task, budget, timeline, message, page, status, ip_hash, user_agent, created_at)
         VALUES (?, ?, ?, ?, ?, ?, ?, \'new\', ?, ?, ?)'
    );
    $stmt->execute([
        $name,
        $contact,
        $task,
        $budget,
        $timeline,
        $message,
        $meta['page'],
        $meta['ip_hash'],
        $meta['user_agent'],
        $now,
    ]);
    $leadId = (int) $db->lastInsertId();

    $body = "ID: {$leadId}\nИмя: {$name}\nКонтакт: {$contact}\n"
        . "Задача: {$task}\nБюджет: {$budget}\nСроки: {$timeline}\n"
        . "Сообщение: {$message}\nСтраница: {$meta['page']}\nВремя: {$now}";
    stacklight_notify('Stacklight: заявка на внедрение', $body);

    stacklight_json(200, [
        'ok' => true,
        'id' => $leadId,
        'message' => 'Заявка отправлена. Свяжемся в течение рабочего дня.',
    ]);
});
