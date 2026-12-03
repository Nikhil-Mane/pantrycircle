# Deploy PantryCircle to Azure for a short demo

Overview, costs and risks: [DEPLOY-AZURE-PLAN.md](DEPLOY-AZURE-PLAN.md).

Manual commands for **Windows PowerShell**, run from the `pantrycircle` folder. **Status: written but not yet run.** Nothing is deployed until you run these steps.

> **These steps create resources that cost money.** For 3 days expect about USD 3–8 on pay-as-you-go, or nothing out of pocket while free credit covers it. Delete everything afterwards ([step 12](#12-delete-everything)). A forgotten deployment is roughly USD 40–60 a month.

## Before you start
- Docker Desktop running; Azure CLI installed.
- No email account is needed: the app sends all email to a test inbox (Mailpit) that you host with it.
- Keep one PowerShell window open for all steps: the variables live only in that window.

## 1. Sign in and choose names
```powershell
az login
az account show --query "{name:name, id:id}" -o table      # check it is the right subscription
az extension add --name containerapp --upgrade
foreach ($p in "Microsoft.App","Microsoft.OperationalInsights","Microsoft.DBforPostgreSQL","Microsoft.ContainerRegistry","Microsoft.Storage","Microsoft.CognitiveServices") { az provider register -n $p --wait }

$RG  = "pantrycircle-rg"
$LOC = "centralindia"
$ID  = -join ((97..122) + (48..57) | Get-Random -Count 6 | ForEach-Object { [char]$_ })   # makes names unique
$PG  = "pc-db-$ID"
$ACR = "pcacr$ID"
$ST  = "pcmedia$ID"
$CS  = "pc-safety-$ID"
$ENVNAME = "pc-env"
$APP = "pantrycircle"
$MAIL = "pc-mail"

function New-Secret($length) { "aA1" + -join ((48..57) + (65..90) + (97..122) | Get-Random -Count $length | ForEach-Object { [char]$_ }) }
$DbPassword = New-Secret 30
$SecretKey  = (New-Secret 55) + (New-Secret 10)
$MailPass   = New-Secret 17                      # password for the test inbox
```

## 2. Resource group and budget alert
```powershell
az group create -n $RG -l $LOC
```
In the Azure portal open **Cost Management → Budgets** and create a budget of USD 5 on `pantrycircle-rg` with an email alert. An alert warns; it does not stop spending.

## 3. Database
```powershell
az postgres flexible-server create -g $RG -n $PG -l $LOC --tier Burstable --sku-name Standard_B1ms `
  --storage-size 32 --version 17 --admin-user pantryadmin --admin-password $DbPassword --public-access 0.0.0.0
az postgres flexible-server db create -g $RG -s $PG --name pantrycircle
az postgres flexible-server parameter set -g $RG -s $PG --name azure.extensions --value PG_TRGM
$MyIp = (Invoke-RestMethod https://api.ipify.org)
az postgres flexible-server firewall-rule create -g $RG -s $PG --name my-computer --start-ip-address $MyIp --end-ip-address $MyIp
$DbHost = "$PG.postgres.database.azure.com"
```
`--public-access 0.0.0.0` lets Azure services connect; the second rule lets your computer connect for step 7.

## 4. File storage for photos and videos
```powershell
az storage account create -g $RG -n $ST -l $LOC --sku Standard_LRS --kind StorageV2
az storage share-rm create -g $RG --storage-account $ST --name media --quota 5
$StKey = az storage account keys list -g $RG -n $ST --query "[0].value" -o tsv
```

## 5. AI content checking (free tier)
```powershell
az cognitiveservices account create -g $RG -n $CS -l $LOC --kind ContentSafety --sku F0 --yes
$SafetyEndpoint = az cognitiveservices account show -g $RG -n $CS --query properties.endpoint -o tsv
$SafetyKey      = az cognitiveservices account keys list -g $RG -n $CS --query key1 -o tsv
```
If the region does not offer it, repeat with another one, for example `-l southindia` or `-l eastus`. Only one free (F0) resource is allowed per subscription.

## 6. Build and upload the image
```powershell
az acr create -g $RG -n $ACR --sku Basic --admin-enabled true
az acr login -n $ACR
$IMAGE = "$ACR.azurecr.io/pantrycircle:1"
docker build -t $IMAGE .
docker push $IMAGE
$AcrPass = az acr credential show -n $ACR --query "passwords[0].value" -o tsv
```

## 7. Create the database tables
```powershell
docker run --rm -e DB_HOST=$DbHost -e DB_USER=pantryadmin -e DB_PASSWORD=$DbPassword -e DB_SSL=true -e SECRET_KEY=$SecretKey $IMAGE alembic upgrade head
```

## 8. Hosting environment, file share and mail inbox
```powershell
az containerapp env create -g $RG -n $ENVNAME -l $LOC
az containerapp env storage set -g $RG -n $ENVNAME --storage-name media `
  --azure-file-account-name $ST --azure-file-account-key $StKey --azure-file-share-name media --access-mode ReadWrite
$EnvId  = az containerapp env show -g $RG -n $ENVNAME --query id -o tsv
$Domain = az containerapp env show -g $RG -n $ENVNAME --query properties.defaultDomain -o tsv
$Url    = "https://$APP.$Domain"
$Url
```

### Mail inbox (Mailpit)
The same test inbox you use locally. It runs as a second small app: the inbox page is public but **password protected**, and its mail port (1025) is open only to apps in this environment. **Nothing is sent to real email addresses.**
```powershell
$MailYaml = "$env:TEMP\pantrycircle-mail.yaml"
$MailSettings = @"
location: $LOC
type: Microsoft.App/containerApps
properties:
  managedEnvironmentId: $EnvId
  configuration:
    activeRevisionsMode: Single
    ingress:
      external: true
      targetPort: 8025
      transport: http
      additionalPortMappings:
        - external: false
          targetPort: 1025
          exposedPort: 1025
    secrets:
      - name: ui-auth
        value: "inbox:$MailPass"
  template:
    containers:
      - name: mail
        image: docker.io/axllent/mailpit:v1.34.0
        resources:
          cpu: 0.25
          memory: 0.5Gi
        env:
          - { name: MP_UI_AUTH, secretRef: ui-auth }
          - { name: MP_MAX_MESSAGES, value: "5000" }
    scale:
      minReplicas: 1
      maxReplicas: 1
"@
[System.IO.File]::WriteAllText($MailYaml, $MailSettings)
az containerapp create -g $RG -n $MAIL --yaml $MailYaml
Remove-Item $MailYaml
$MailUrl = "https://$MAIL.$Domain"
"Inbox: $MailUrl    user: inbox    password: $MailPass"
try { Invoke-WebRequest $MailUrl -UseBasicParsing | Out-Null; "WARNING: the inbox opened without a password" } catch { "Good: the inbox asks for a password" }
```
Keep that password. **Anyone who has it can read every activation link and login code, and so take over any account.** Share it only with your interviewer.

## 9. Create the app
The settings file holds passwords, so it is written to your **temporary folder**, not the project, and deleted straight after.
```powershell
$Yaml = "$env:TEMP\pantrycircle-app.yaml"
$Settings = @"
location: $LOC
type: Microsoft.App/containerApps
properties:
  managedEnvironmentId: $EnvId
  configuration:
    activeRevisionsMode: Single
    ingress:
      external: true
      targetPort: 8000
      transport: auto
    registries:
      - server: $ACR.azurecr.io
        username: $ACR
        passwordSecretRef: acr-password
    secrets:
      - name: acr-password
        value: "$AcrPass"
      - name: db-password
        value: "$DbPassword"
      - name: secret-key
        value: "$SecretKey"
      - name: safety-key
        value: "$SafetyKey"
  template:
    containers:
      - name: app
        image: $IMAGE
        resources:
          cpu: 0.5
          memory: 1Gi
        env:
          - { name: ENVIRONMENT, value: "production" }
          - { name: PUBLIC_BASE_URL, value: "$Url" }
          - { name: DB_HOST, value: "$DbHost" }
          - { name: DB_USER, value: "pantryadmin" }
          - { name: DB_PASSWORD, secretRef: db-password }
          - { name: DB_SSL, value: "true" }
          - { name: SECRET_KEY, secretRef: secret-key }
          - { name: SMTP_HOST, value: "$MAIL" }
          - { name: SMTP_PORT, value: "1025" }
          - { name: SMTP_STARTTLS, value: "false" }
          - { name: MAIL_FROM, value: "PantryCircle <no-reply@pantrycircle.local>" }
          - { name: MODERATION_PROVIDER, value: "azure" }
          - { name: AZURE_CONTENT_SAFETY_ENDPOINT, value: "$SafetyEndpoint" }
          - { name: AZURE_CONTENT_SAFETY_KEY, secretRef: safety-key }
          - { name: MODERATION_RULES_APPROVE_IMAGES, value: "false" }
          - { name: TRUSTED_PROXY_COUNT, value: "1" }
        volumeMounts:
          - volumeName: media
            mountPath: /app/media
        probes:
          - type: Liveness
            httpGet: { path: /api/v1/health/live, port: 8000 }
            periodSeconds: 30
          - type: Readiness
            httpGet: { path: /api/v1/health/ready, port: 8000 }
            periodSeconds: 15
    scale:
      minReplicas: 1
      maxReplicas: 1
    volumes:
      - name: media
        storageType: AzureFile
        storageName: media
"@
[System.IO.File]::WriteAllText($Yaml, $Settings)   # plain UTF-8, which Azure reads reliably
az containerapp create -g $RG -n $APP --yaml $Yaml
Remove-Item $Yaml
az containerapp show -g $RG -n $APP --query properties.configuration.ingress.fqdn -o tsv   # should match $Url
```

## 10. First checks, then the administrator
```powershell
Invoke-RestMethod "$Url/api/v1/health/ready"
az containerapp logs show -g $RG -n $APP --tail 50
```
1. Open `$Url` and sign up with any email address, for example `admin@example.com`. Open the inbox at `$MailUrl` (user `inbox`) and use the confirmation link there. **Do this first: it proves the app can reach the mail inbox.**
2. Grant the administrator role:
   ```powershell
   az containerapp exec -g $RG -n $APP --command sh
   ```
   Then, at the prompt **inside the container**, replace `your_username` and run:
   ```sh
   python -m app.admin_cli grant your_username
   exit
   ```
3. Log in again; the 6-digit code appears in the inbox.
4. Add a few recipes. Use new passwords, never the local demo ones.

### If something fails
| Symptom | Try |
|---|---|
| Photo upload fails with a server error | The app runs as user 10001 and may not be allowed to write to the share. In step 9 add `mountOptions: "uid=10001,gid=10001"` under the `media` volume in the text, run the `$Yaml`, `$Settings` and `WriteAllText` lines again, then run `az containerapp update -g $RG -n $APP --yaml $Yaml` |
| Comments or pictures are all "awaiting review" | The AI check is failing. Check the logs, endpoint and key. To fall back, set `MODERATION_PROVIDER` to `rules` |
| No email in the inbox | Check `az containerapp logs show -g $RG -n $APP --tail 50` for mail errors, and that `$MAIL` is running. Reaching Mailpit on its extra port has not been tried yet; if the app cannot connect, stop here and report the log lines |
| "The request was blocked" | `PUBLIC_BASE_URL` must be exactly the address in the browser |
| Database connection errors | Check the firewall rules and that `DB_SSL` is `true` |

## 11. Checks on the live site
- [ ] Inbox asks for its password; sign up, confirm from the inbox, log in with the emailed code
- [ ] Upload a photo and a video; approve in Admin; play it from a second account
- [ ] Search, filters, sorting, language menu, phone view
- [ ] Post a harmless comment; post a clearly abusive one and see it blocked or held, and the warning email
- [ ] Subscribe (email appears in the inbox); chat between two browsers
- [ ] Note: restarting the mail app empties the inbox
- [ ] Restart and confirm data and uploads remain:
      `az containerapp revision restart -g $RG -n $APP --revision (az containerapp revision list -g $RG -n $APP --query "[0].name" -o tsv)`
- [ ] Rate limits use real visitor addresses: sign-up limit rows should show your public address, not an internal `100.x` or `10.x` one
- [ ] Next day: look at **Cost Management** in the portal

## 12. Delete everything
Optional backup first:
```powershell
$Backup = New-Item -ItemType Directory -Force "$HOME\pantrycircle-backup"
docker run --rm -e PGPASSWORD=$DbPassword -v "$($Backup.FullName):/backup" postgres:17-alpine `
  pg_dump "host=$DbHost user=pantryadmin dbname=pantrycircle sslmode=require" -f /backup/pantrycircle.sql
```
The backup (in `pantrycircle-backup` in your user folder) holds personal data and password hashes: keep it private and do not submit it.

```powershell
az group delete -n pantrycircle-rg        # asks you to confirm; removes every resource above
```
Then check Cost Management the next day.

## What to give the interviewer
The app address, a sample account and its password, and the inbox address with its password. Send passwords privately, not inside the submitted code.

## Limits
Email goes only to the test inbox, never to real addresses. One app instance and one database. Suitable for a short demonstration, not for high availability or heavy traffic.
