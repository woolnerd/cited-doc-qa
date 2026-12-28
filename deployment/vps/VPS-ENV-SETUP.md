# VPS Environment Setup

## Creating the .env.production file on VPS

Create a `.env.production` file with your configuration.

### Step 1: Copy the example file

```bash
# On VPS
cd ~/production-rag-system
umask 077
cp -n .env.vps.example .env.production
```

### Step 2: Edit the .env.production file

```bash
nano .env.production
```

### Step 3: Update the following values

**Required - PostgreSQL Password:**
```bash
POSTGRES_PASSWORD=the_restricted_rag_user_password
```

Use the OpenRouter key and the production model settings in
[the VPS example](../../.env.vps.example). Direct provider keys are optional
when all three providers use OpenRouter.

### Step 4. Secure the application settings

```bash
chmod 600 .env.production
```

Follow the [deployment checklist](VPS_DEPLOYMENT_CHECKLIST.md) to provision
the separate database administrator password and verify the application.
