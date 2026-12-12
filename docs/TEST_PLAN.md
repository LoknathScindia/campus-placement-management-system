# Test Plan

## Test environment

Use PostgreSQL only. Set `TEST_DATABASE_URL` to an isolated database ending in `_test`; tests reject any URL equal to the application database. Create the database before running tests. Use deterministic UTC timestamps and synthetic identities.

## Mandatory cases

The pytest files implement IT-01 through IT-08, ST-01 through ST-08, AT-01 through AT-04, plus unit boundary cases. The report's performance and restore cases require an operational environment and therefore have reproducible commands rather than fabricated pass results.

## Manual accessibility and compatibility checks

1. Tab through login, profile, drive, and report forms; each control must receive visible browser focus.
2. Submit each key form with missing data and verify that a clear validation error is displayed.
3. Verify the student dashboard and drive list at 320px width and a current desktop browser.
4. Verify the three role workflows in current Chrome/Edge and one mobile browser supported by the college.

## Backup/restore procedure

```powershell
# Backup (from project directory)
docker compose exec -T db pg_dump -U cpms -Fc cpms > cpms-backup.dump

# Create or select a disposable restore target, then restore it
Get-Content -Encoding Byte cpms-backup.dump | docker compose exec -T db pg_restore -U cpms -d cpms_restore --clean --if-exists
```

Measure elapsed time and compare the restored data timestamp to the most recent backup. The target is RTO <= 4 hours and RPO <= 24 hours.
