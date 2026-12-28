# RAG production deployment

Run from /root/production-rag-system. See [database recovery](ROLLBACK.md)
before changing a live volume. Never initialize over an existing installation.

### 1. Provision a new VPS only

Create .env.production from .env.vps.example with the restricted rag_user
credentials. Generate a separate administrator password once on the server.
Keep both files mode 600 and outside version control.

```bash
set -eu
umask 077
test ! -e .env.postgres
printf 'POSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" > .env.postgres
docker network create production-rag-system_rag-network
docker volume create cited-doc-qa-pg16
docker compose -f docker-compose.db.yml up -d --wait --wait-timeout 90
docker exec -it rag-postgres psql -U postgres
```

Inside psql, use the same restricted password as .env.production.

```sql
CREATE ROLE rag_user LOGIN;
\password rag_user
CREATE DATABASE rag_db OWNER rag_user;
\connect rag_db
CREATE EXTENSION vector;
\q
```

Restore a verified logical dump with pg_restore as postgres, or apply the
numbered migrations as rag_user for a fresh install and load shared documents.
Verify the embedding model and dimensions against the stored vectors.

### 2. Routine deployment

Merge through a PR. The workflow waits for the separate database project,
then deploys the app. To start both from an existing provisioned checkout:

```bash
docker compose -f docker-compose.db.yml up -d --wait --wait-timeout 90
docker compose -f docker-compose.prod.yml up -d --wait --wait-timeout 120
```

### 3. Verify Deployment

A healthy HTTP server can still have a broken database connection. Check
that a fresh session can list the shared documents and request a cited answer.

```bash
curl -fsS 'http://localhost:8001/api/documents?session_id=session_smoke_check' |
  jq -e 'any(.documents[]; .session_id == "global" and .status == "ready")'
curl -fsS http://localhost:8001/api/query -H 'Content-Type: application/json' \
  -d '{"session_id":"session_smoke_check","query":"What does the WSC manual cover?","top_k":5}' |
  jq -e '.sources | length > 0'
```

## Troubleshooting

### PostgreSQL Connection Failed

**Error:** "password authentication failed for user 'rag_user'"

**Fix:**
1. Check password in .env.production matches the one used in database setup
2. Verify database was created: `docker exec rag-postgres psql -U rag_user -d rag_db -c "SELECT 1;"`

### Network Connection Issues

**Error:** "could not translate host name 'rag-postgres'"

**Fix:**
1. Verify docker-compose.prod.yml includes the network configuration
2. Check both containers with `docker network inspect production-rag-system_rag-network`
3. Restart containers: `docker compose -f docker-compose.prod.yml up -d --wait`

### Search Returns No Results

**Check:**
1. Verify migrations were applied: logs should show table creation
2. Check if documents/chunks exist in database
3. Test search function directly:
   ```bash
   docker exec rag-postgres psql -U rag_user -d rag_db -c "SELECT COUNT(*) FROM chunks;"
   ```

See [the rollback guide](ROLLBACK.md) for recovery commands.
