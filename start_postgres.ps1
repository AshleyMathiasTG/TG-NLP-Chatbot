# Start the portable PostgreSQL server for Rosendin Electric.
# Use after Windows reboots — Postgres is NOT installed as a service.
$pgRoot = 'C:\Users\AshleyMathias\PostgresPortable'
$bin    = "$pgRoot\pgsql\bin"
$data   = "$pgRoot\data"
$log    = "$pgRoot\postgres.log"

$status = & "$bin\pg_ctl.exe" -D $data status 2>&1
if ($status -match 'server is running') {
    Write-Host "PostgreSQL already running." -ForegroundColor Green
    & "$bin\pg_ctl.exe" -D $data status
} else {
    & "$bin\pg_ctl.exe" -D $data -l $log -o '-p 5433' start
}
Write-Host ""
Write-Host "Listening on port 5433. To stop: pg_ctl -D `"$data`" stop"
