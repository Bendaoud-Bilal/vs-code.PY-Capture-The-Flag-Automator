$base = "https://nexus-security.club"
$user = Read-Host "CTFd username"
$pass = Read-Host "CTFd password" -AsSecureString
$plain = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($pass))

$ch14 = Invoke-RestMethod -Method Post -Uri "http://localhost:8003/fetch" -ContentType "application/json" -Body (@{
        base_url = $base; username = $user; password = $plain; challenge_id = 14
    } | ConvertTo-Json -Depth 6)

$ch18 = Invoke-RestMethod -Method Post -Uri "http://localhost:8003/fetch" -ContentType "application/json" -Body (@{
        base_url = $base; username = $user; password = $plain; challenge_id = 18
    } | ConvertTo-Json -Depth 6)

$ch14 | ConvertTo-Json -Depth 6
$ch18 | ConvertTo-Json -Depth 6