<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

stacklight_handle(static function (): void {
    $data = stacklight_json_body(sameOrigin: true);
    if (stacklight_is_spam($data)) {
        stacklight_json(200, ['ok' => true]);
    }

    $event = $data['event'] ?? null;
    if (count($data) !== 1 || !in_array($event, ['quiz_complete', 'quiz_tool_click', 'search_no_results'], true)) {
        stacklight_fail(422, 'invalid_event', 'Ожидается одно поддерживаемое событие.');
    }

    $db = stacklight_db();
    stacklight_check_rate(stacklight_config(), $db, 'metrics');
    stacklight_increment_metric($db, $event, gmdate('Y-m-d'));
    stacklight_json(200, ['ok' => true]);
});
