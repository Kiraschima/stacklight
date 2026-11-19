<?php
declare(strict_types=1);

require __DIR__ . '/lib.php';

$config = stacklight_config();
$isCli = stacklight_is_cli();

if (!$isCli) {
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: no-store');
    $key = trim((string) ($_GET['key'] ?? ''));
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

$stmt = $db->query(
    "SELECT * FROM subscribers
     WHERE status = 'subscribed' AND welcome_step BETWEEN 1 AND 2
     ORDER BY last_sent_at ASC LIMIT 50"
);
$subscribers = $stmt->fetchAll();

foreach ($subscribers as $subscriber) {
    $step = (int) $subscriber['welcome_step'];
    $nextStep = $step + 1;
    $delayHours = $nextStep === 2 ? 24 : 72;
    $lastSent = strtotime((string) $subscriber['last_sent_at']);
    if ($lastSent === false) {
        $lastSent = strtotime((string) $subscriber['confirmed_at']);
    }
    if ($lastSent === false || $now < $lastSent + ($delayHours * 3600)) {
        $skipped++;
        continue;
    }

    $unsubscribeToken = trim((string) $subscriber['unsubscribe_token']);
    if ($unsubscribeToken === '') {
        $unsubscribeToken = stacklight_token();
        $update = $db->prepare('UPDATE subscribers SET unsubscribe_token = ? WHERE id = ?');
        $update->execute([$unsubscribeToken, (int) $subscriber['id']]);
    }
    $unsubscribeUrl = $site . '/api/unsubscribe.php?token=' . rawurlencode($unsubscribeToken);
    [$subject, $html, $text] = stacklight_welcome_email($nextStep, $unsubscribeUrl);

    if (stacklight_send_mail((string) $subscriber['email'], $subject, $html, $text, $unsubscribeUrl)) {
        $update = $db->prepare(
            'UPDATE subscribers SET welcome_step = ?, last_sent_at = ?, updated_at = ? WHERE id = ?'
        );
        $update->execute([$nextStep, gmdate('c'), gmdate('c'), (int) $subscriber['id']]);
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
        'details' => $details,
    ], JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES);
}
