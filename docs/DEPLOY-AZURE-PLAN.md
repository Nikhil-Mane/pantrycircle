# PantryCircle: Azure deployment plan for a 2–3 day demo

**Status:** planned. Nothing has been created in Azure and the steps have not been run. Updated 3 December 2026.
**Commands:** [DEPLOY-AZURE.md](DEPLOY-AZURE.md).

## 1. Goal
Run the application on a public Azure address for 2–3 days for the interview, at low cost, then delete everything.

## 2. Setup
```
Browser --HTTPS--> pantrycircle  (Container Apps: website, API, email worker)
                      |            |              |                 |
                 PostgreSQL    Azure Files   AI Content        pc-mail (Container Apps: Mailpit)
                 (SSL)         (uploads)     Safety (free)     mail port 1025, inside Azure only
                                                                    ^
Browser --HTTPS + password------------------------------------ inbox page
```

| Part | Choice | Note |
|---|---|---|
| Application | Container Apps, 1 replica always on, 0.5 vCPU / 1 GiB | One address for website, API and chat |
| Database | PostgreSQL Flexible Server, B1ms, 32 GB | SSL on |
| Photos and videos | Azure Files share at `/app/media` | No code change |
| Email | **Mailpit**, a second small app (0.25 vCPU / 0.5 GiB) | Same as local use. **No email account needed; nothing reaches real addresses** |
| AI moderation | Azure AI Content Safety, free tier F0 | The one AI feature |
| Images | Azure Container Registry, Basic | |
| Region | Central India | Use a nearby region for the AI service if it is not offered there |

## 3. Cost for 3 days (72 hours)
Prices come mostly from third-party sites. **Confirm in the Azure Pricing Calculator before creating anything.**

| Service | 3-day cost (USD) |
|---|---|
| Container Apps, application and mail inbox together | about 0.5. Together they use about 194,400 vCPU-seconds and 388,800 GiB-seconds, slightly above the monthly free grant (180,000 / 360,000) |
| PostgreSQL B1ms and storage | about 2.2 |
| Container Registry | about 0.5 |
| Azure Files | under 0.1 |
| AI Content Safety (F0), mail software, HTTPS certificate | 0 |
| **Total** | **about 3–8 USD (roughly ₹250–700)** |

| Account type | You pay |
|---|---|
| New free account (USD 200 credit, 30 days) | 0 |
| Azure for Students (USD 100 credit) | 0 |
| Pay-as-you-go | about 3–8 USD plus tax |

Left running for a month it would be roughly 40–70 USD. A budget alert at 5 USD warns you but does not stop spending.

## 4. Email with Mailpit
- The application sends every email to `pc-mail` on port 1025. That port is not open to the internet.
- The inbox page is public but needs a user name (`inbox`) and a generated password.
- Anyone, including the interviewer, can sign up with any email address and open the inbox for the confirmation link or login code.
- **Anyone with the inbox password can read every login code and reset link, and so take over any account.** Share it privately and never put it in submitted code.
- Restarting the mail app empties the inbox.

## 5. Code and document changes
| Change | Status |
|---|---|
| `TRUSTED_PROXY_COUNT`, so rate limits apply to each visitor behind Azure's front door | ✅ Done; address logic checked with six cases. Not yet rebuilt in Docker or tried on Azure |
| Deployment commands ([DEPLOY-AZURE.md](DEPLOY-AZURE.md)) | ✅ Written; command syntax and settings files checked, not run |
| Application code for Mailpit | None needed |

## 6. What the owner needs
- Know the Azure account type; sign in with `az login`.
- Docker Desktop running.
- The dates the application must be online.
- Approve each step that creates billable resources.

## 7. Steps (about 3–4 hours, a day before the demo)
| Step | Action |
|---|---|
| 1–2 | Sign in, choose names, create the resource group and budget alert |
| 3 | Database, firewall rules, allow the `pg_trgm` extension |
| 4 | Storage account and file share |
| 5 | AI Content Safety (F0) |
| 6 | Build and upload the application image |
| 7 | Create the database tables |
| 8 | Hosting environment, file share, **mail inbox** |
| 9 | Create the application with its settings and secrets |
| 10 | First sign-up (proves email works), grant the administrator, add sample recipes with new passwords |
| 11 | Check the live site |
| 12 | Back up if wanted, then delete everything |

## 8. Risks to test on day one
| Risk | Fallback |
|---|---|
| The application reaching Mailpit on its extra port is supported by the Azure documentation but untried | If no email appears, check the logs; otherwise use one small Linux VM running the existing Docker Compose file |
| The Azure AI connection was only tested with a simulated service | Use the word list; pictures then wait for administrator approval |
| Writing uploads to the file share as a non-administrator container user is unverified | Adjust mount settings, or use the VM fallback |
| A 50 MB video upload through Azure is unverified | Show a smaller video |
| Anyone with the link can sign up | Share the link privately |

## 9. Checks on the live site
Health pages; inbox asks for its password; sign up and confirm from the inbox; login with the emailed code; upload photo and video, approve, play from a second account; search and filters; blocked comment and warning email; subscription email; chat between two browsers; language menu; phone view; restart the application and confirm data and uploads remain; next day, check the cost page.

## 10. Hand-over to the interviewer
Application address, a sample account and password, inbox address and password. Say that emails go to a test inbox, not to real addresses.

## 11. Removal after the demo
Optionally back up the database, then delete the resource group `pantrycircle-rg`. Confirm the next day that nothing is still charged.

## 12. Limits
One application instance and one database: suitable for a short demonstration, not for high availability or heavy traffic. Real email delivery is not provided.

## Sources
- [Container Apps pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/)
- [Container Apps ingress](https://learn.microsoft.com/en-us/azure/container-apps/ingress-overview) and [extra ports](https://learn.microsoft.com/en-us/azure/container-apps/ingress-how-to)
- [PostgreSQL B1ms price (third party)](https://www.bytebase.com/dbcost/azure-flexible/instance/B1ms/)
- [Content Safety pricing](https://azure.microsoft.com/en-in/pricing/details/content-safety/)
- [Mailpit password protection](https://mailpit.axllent.org/docs/configuration/http/)
- [Free account terms (third party)](https://dev.to/epifive/azure-free-account-in-2026-200-credit-12-month-and-always-free-services-13km)

The registry price, file storage cost and rupee conversion are estimates not confirmed by these sources.
