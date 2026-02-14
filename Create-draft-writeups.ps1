$apiKey = Read-Host "WRITEUP_API_KEY"

Invoke-RestMethod -Method Post -Uri "http://localhost:8002/writeup" -ContentType "application/json" -Headers @{ "X-API-Key" = $apiKey } -Body (@{
        challenge_id = 14; title = $ch14.name; category = $ch14.category; url = "$base/challenges"; availability = @{status_code = 200; final_url = "$base/challenges" }; notes = "Draft only (no solve steps)."; artifacts = $ch14.attachments
    } | ConvertTo-Json -Depth 6)

Invoke-RestMethod -Method Post -Uri "http://localhost:8002/writeup" -ContentType "application/json" -Headers @{ "X-API-Key" = $apiKey } -Body (@{
        challenge_id = 18; title = $ch18.name; category = $ch18.category; url = "$base/challenges"; availability = @{status_code = 200; final_url = "$base/challenges" }; notes = "Draft only (no solve steps)."; artifacts = $ch18.attachments
    } | ConvertTo-Json -Depth 6)