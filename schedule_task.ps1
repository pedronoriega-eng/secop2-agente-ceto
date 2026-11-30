# Script de Desactivación y Limpieza Definitiva de Tareas Locales Windows
$TaskNames = @("SECOP2_CETO_MAPE_K_Agent", "SECOP2_CETO_MAPE_K_Agent_Backup")

foreach ($t in $TaskNames) {
    try {
        Unregister-ScheduledTask -TaskName $t -Confirm:$false -ErrorAction Stop
        Write-Host "[OK] Tarea programada local '$t' eliminada exitosamente." -ForegroundColor Green
    } catch {
        Write-Host "[INFO] La tarea programada local '$t' ya no existe en el sistema." -ForegroundColor Yellow
    }
}


