session_start();
if (!isset($_SESSION['user_id'])) {
echo json_encode(['status' => 'error', 'message' => 'Вы не авторизованы']);
exit;
}
$user_id = $_SESSION['user_id'];