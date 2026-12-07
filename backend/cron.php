<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$isCli = stacklight_is_cli();

if (!$isCli) {
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    $key = trim((string) ($_SERVER['HTTP_X_CRON_KEY'] ?? ''));
    $expected = (string) $config['cron_key'];
    if ($expected === '' || $key === '' || !hash_equals($expected, $key)) {
        http_response_code(403);
        echo json_encode(['ok' => false, 'error' => 'forbidden'], JSON_UNESCAPED_UNICODE);
        exit;
    }
}

if (!(bool) $config['newsletter']['welcome_sequence']) {
    $message = 'welcome sequence disabled';
    if ($isCli) {
        echo $message . PHP_EOL;
    } else {
        echo json_encode(['ok' => true, 'skipped' => $message], JSON_UNESCAPED_UNICODE);
    }
    exit;
}

$db = stacklight_db();
$lockPath = stacklight_data_dir($config) . DIRECTORY_SEPARATOR . 'cron.lock';
$lock = @fopen($lockPath, 'c');
if ($lock === false || !flock($lock, LOCK_EX | LOCK_NB)) {
    if ($lock !== false) {
        fclose($lock);
    }
    if ($isCli) {
        echo 'cron already running' . PHP_EOL;
    } else {
        echo json_encode(['ok' => true, 'skipped' => 'already running'], JSON_UNESCAPED_UNICODE);
    }
    exit;
}

$now = time();
$site = stacklight_site_url($config);
$sent = 0;
$failed = 0;
$skipped = 0;
$details = [];

$stmt = $db->prepare(
    "SELECT * FROM subscribers
     WHERE status = 'subscribed'
       AND (
           (welcome_step = 0 AND confirmed_at <> '' AND confirmed_at <= ?)
           OR (welcome_step = 1 AND COALESCE(NULLIF(last_sent_at, ''), NULLIF(confirmed_at, '')) <= ?)
           OR (welcome_step = 2 AND COALESCE(NULLIF(last_sent_at, ''), NULLIF(confirmed_at, '')) <= ?)
       )
     ORDER BY COALESCE(NULLIF(last_sent_at, ''), confirmed_at) ASC LIMIT 50"
);
$stmt->execute([gmdate('c', $now - 300), gmdate('c', $now - 86400), gmdate('c', $now - 259200)]);
$subscribers = $stmt->fetchAll();

foreach ($subscribers as $subscriber) {
    $step = (int) $subscriber['welcome_step'];
    $nextStep = $step + 1;
    $unsubscribeToken = trim((string) $subscriber['unsubscribe_token']);
    if ($unsubscribeToken === '') {
        $unsubscribeToken = stacklight_token();
        $update = $db->prepare(
            "UPDATE subscribers SET unsubscribe_token = ?
             WHERE id = ? AND status = 'subscribed' AND unsubscribe_token = ''"
        );
        $update->execute([$unsubscribeToken, (int) $subscriber['id']]);
        if ($update->rowCount() !== 1) {
            $skipped++;
            continue;
        }
    }

    if (stacklight_send_welcome_step($db, (string) $subscriber['email'], $nextStep, $unsubscribeToken, $site)) {
        $sent++;
        $details[] = ['email' => $subscriber['email'], 'step' => $nextStep, 'status' => 'sent'];
    } else {
        $failed++;
        $details[] = ['email' => $subscriber['email'], 'step' => $nextStep, 'status' => 'failed'];
    }
}

$pruned = 0;
try {
    $cutoff = gmdate('c', $now - (30 * 86400));
    $stmt = $db->prepare("DELETE FROM subscribers WHERE status = 'pending' AND updated_at < ?");
    $stmt->execute([$cutoff]);
    $pruned = $stmt->rowCount();
    $db->prepare('DELETE FROM rate_limits WHERE reset_at < ?')->execute([$now - 86400]);
} catch (Throwable $e) {
    error_log('Stacklight cron cleanup: ' . $e->getMessage());
}

flock($lock, LOCK_UN);
fclose($lock);

if ($isCli) {
    echo "sent={$sent} failed={$failed} skipped={$skipped} pruned={$pruned}" . PHP_EOL;
    foreach ($details as $detail) {
        echo $detail['email'] . ' step=' . $detail['step'] . ' ' . $detail['status'] . PHP_EOL;
    }
} else {
    echo json_encode([
        'ok' => true,
        'sent' => $sent,
        'failed' => $failed,
        'skipped' => $skipped,
        'pruned' => $pruned,
    ], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}
