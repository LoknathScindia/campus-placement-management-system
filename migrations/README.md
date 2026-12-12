# Database migrations

The initial migration is PostgreSQL-specific because `Drive.eligible_branches` is stored as a validated PostgreSQL `ARRAY(VARCHAR)` and the domain status fields are PostgreSQL enums. Apply it with:

```powershell
docker compose exec web flask --app wsgi db upgrade
```

Do not apply it to a production database without an approved backup and migration review.
