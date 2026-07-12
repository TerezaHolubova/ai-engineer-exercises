# DÍL 9 — AZURE DEPLOYMENT: Z KONTEJNERU DO CLOUDU

*Cíl dílu: nasadit službu z Dílů 6–8 na Azure — s Azure OpenAI jako model providerem, Container Apps jako runtimem, Key Vault na tajemství a CD pipeline z GitHubu. Azure volíme strategicky: máš z něj pracovní zázemí (DevOps, Databricks) a dominuje enterprise inzerátům ve Vídni i Praze („Azure OpenAI, Azure AI Foundry" se v nich objevuje doslovně). Koncepty jsou přenositelné 1:1 na AWS/GCP — jiná jména, stejný tvar.*

## 9.1 Azure OpenAI — čím se liší od přímého OpenAI API

Azure OpenAI = stejné modely, jiný kontrakt provozu:

- **Deployment model:** nevoláš „gpt-4o", ale **svůj pojmenovaný deployment** konkrétního modelu ve tvém **resource** v konkrétním regionu. Vytváříš přes portál / `az cognitiveservices` / Azure AI Foundry.
- **Endpoint + klíč (nebo Entra ID):** `https://<resource>.openai.azure.com/`, auth klíčem nebo — produkčně lépe — **Entra ID (managed identity)**: žádný klíč neexistuje, službě se přidělí role `Cognitive Services OpenAI User`.
- **Enterprise vlastnosti, kvůli kterým ho firmy volí (interview!):** data residency (EU regiony — GDPR odpověď z Dílu 8), prompty se nepoužívají k trénování, privátní networking (Private Link), content filtering vestavěný (konfigurovatelné kategorie — počítej s ním v testech, umí odmítnout i nevinné věci), SLA a kvóty per deployment (TPM — tokens per minute; 429 řešíš stejně jako u OpenAI: tenacity z Dílu 1).

```python
# uv add openai — Azure klient je součást OpenAI SDK
from openai import AsyncAzureOpenAI

client = AsyncAzureOpenAI(
    azure_endpoint=settings.azure_openai_endpoint,
    api_key=settings.azure_openai_api_key,           # v prod nahradí managed identity
    api_version="2024-10-21",
)
resp = await client.chat.completions.create(
    model="gpt-4o-mini-deploy",       # ← JMÉNO DEPLOYMENTU, ne modelu!
    messages=[...],
)
```

Díky Protocol vrstvě z Dílu 2.5 je Azure jen další implementace `ChatClient` — aplikace se nemění. (Přesně proto ses ji učila psát.)

## 9.2 Azure Container Apps (ACA) — serverless kontejnery

ACA = „dej mi image, já se postarám" (pod kapotou Kubernetes, který nevidíš): HTTPS ingress s certifikátem, autoscaling **včetně scale-to-zero** (dev prostředí o víkendu nestojí nic), revize (immutable verze nasazení → rollback jedním příkazem), secrets, managed identity. Pro AI API je to sladké místo mezi „VM, o kterou se staráš" a „Kubernetes, který nepotřebuješ" — a přesně tak to zdůvodni na pohovoru.

```bash
# Jednorázový setup (Bicep/Terraform verze = bonusový úkol 9.4)
az group create -n rag-rg -l westeurope
az acr create -n ragregistry123 -g rag-rg --sku Basic          # container registry
az containerapp env create -n rag-env -g rag-rg -l westeurope

# Nasazení
az containerapp create \
  -n rag-api -g rag-rg --environment rag-env \
  --image ragregistry123.azurecr.io/rag-api:abc1234 \
  --registry-server ragregistry123.azurecr.io \
  --target-port 8000 --ingress external \
  --min-replicas 0 --max-replicas 3 \
  --cpu 0.5 --memory 1Gi \
  --secrets "db-url=postgresql://..." \
  --env-vars "DATABASE_URL=secretref:db-url" "ENVIRONMENT=prod"
```

Provozní poznámky:
- **Scale-to-zero trade-off:** cold start (sekundy až desítky sekund — stáhnutí image + start uvicornu). Demo/dev: min 0; produkce s uživateli: min 1. Tohle rozhodnutí umě zdůvodnit = seniorní odpověď na „how do you control cloud cost".
- **Autoscaling pravidla:** default HTTP concurrency; pro LLM API dává smysl škálovat dřív (requesty jsou dlouhé) — nastav nižší concurrency threshold.
- `/health` endpoint z Dílu 6 tady dostává práci: liveness/readiness probes.
- Logy: `az containerapp logs show -n rag-api -g rag-rg --follow` (stdout — proto PYTHONUNBUFFERED).

## 9.3 Secrets: Key Vault + managed identity

Hierarchie zralosti (na pohovoru umě popsat všechny tři a říct, kde jsi):
1. `.env` v repu — diskvalifikace.
2. Secrets v platformě (ACA secrets, GitHub secrets) — OK pro malé věci.
3. **Key Vault + managed identity** — enterprise standard: tajemství centrálně, přístup přes identitu služby (žádný klíč v konfiguraci), audit log přístupů, rotace bez redeploye.

```python
# uv add azure-identity azure-keyvault-secrets
from azure.identity.aio import DefaultAzureCredential
from azure.keyvault.secrets.aio import SecretClient

async def load_secret(name: str) -> str:
    async with DefaultAzureCredential() as cred:        # lokálně: az login; v ACA: managed identity
        async with SecretClient(vault_url=settings.key_vault_url, credential=cred) as kv:
            return (await kv.get_secret(name)).value
```

`DefaultAzureCredential` je klíčový trik: **stejný kód** lokálně (vezme tvoje `az login`) i v cloudu (vezme managed identity). Setup: `az keyvault create` → ulož secrets → přiřaď ACA identitě roli `Key Vault Secrets User`. Ještě lepší: ACA umí Key Vault reference přímo v definici secretů — aplikace pak čte obyčejné env proměnné a o Key Vaultu neví.

## 9.4 CD pipeline: GitHub → Azure

Doplnění CI z Dílu 7 o deploy job (build once, deploy many v praxi):

```yaml
  deploy:
    needs: docker
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    environment: production            # GitHub environment → approval gate zdarma
    steps:
      - uses: azure/login@v2
        with:
          client-id: ${{ secrets.AZURE_CLIENT_ID }}
          tenant-id: ${{ secrets.AZURE_TENANT_ID }}
          subscription-id: ${{ secrets.AZURE_SUBSCRIPTION_ID }}
          # OIDC federated credentials — ŽÁDNÝ dlouhodobý secret v GitHubu (řekni to na pohovoru)
      - run: |
          az containerapp update -n rag-api -g rag-rg \
            --image ragregistry123.azurecr.io/rag-api:${{ github.sha }}
```

**OIDC místo service principal klíče:** GitHub si od Azure vyžádá krátkodobý token na základě federované důvěry — nejlepší praxe 2026, žádný klíč k úniku ani rotaci. Rollback: `az containerapp revision list` → aktivuj předchozí revizi (nebo redeploy staršího SHA).

## 9.5 Kolik to stojí — demo provoz pod kontrolou

Reálný měsíční účet za portfolio demo (West Europe, orientačně): ACA se scale-to-zero jednotky EUR; ACR Basic ~5 €; Key Vault centy; Azure OpenAI dle spotřeby (u dema zanedbatelné s gpt-4o-mini); největší položka bývá **managed Postgres** (~15–30 € i nejmenší) — pro demo je legitimní pgvector jako druhý kontejner v ACA s volume, nebo Neon/Supabase free tier (řekni to v README jako vědomé rozhodnutí: „demo runs pgvector in-container; production would use managed Postgres with HA"). Nastav **budget alert** (`az consumption budget`) na 20 € — zapomenutá služba je nejdražší chyba studentských projektů.

## ✅ ÚKOLY K DÍLU 9

### Úkol 9.1 — Azure OpenAI klient
**Postup:** vytvoř Azure OpenAI resource (EU region) + deployment gpt-4o-mini; implementuj `AzureOpenAIChat(ChatClient)`; přepni celou aplikaci na Azure jen změnou konfigurace.
**DoD:** golden mini-eval (20 otázek) projde na Azure stejně jako na přímém API; NOTES.md: 3 rozdíly, na které jsi narazila (deployment jména, api_version, content filter).

### Úkol 9.2 — Deploy na Container Apps
**Postup:** ACR + push image z CI; ACA app s ingress, health probes, min 0 / max 2; secrets přes ACA (zatím).
**DoD:** veřejná HTTPS URL s funkčním `/docs` a `/v1/chat`; změř cold start po scale-to-zero (zapiš čas); logy dotažené přes az CLI.

### Úkol 9.3 — Key Vault + OIDC deploy
**Postup:** Key Vault se secrets, managed identity pro ACA, Key Vault reference v ACA; GitHub OIDC federace + deploy job dle 9.4 s production environment approval.
**DoD:** v repu ani GitHub secrets není žádný Azure OpenAI klíč (jen OIDC identifikátory); push do main → approval → automatický deploy; rollback na předchozí revizi předveden a zdokumentován.

### Úkol 9.4 (bonus) — Infrastruktura jako kód
**Postup:** přepiš setup do **Bicep** (nebo Terraformu) — resource group, ACR, ACA env+app, Key Vault; `azd`/`az deployment` z čistého předplatného.
**DoD:** infrastruktura vznikne jedním příkazem; IaC soubory v repu. (V inzerátech plus, ne podmínka — ale u enterprise pohovorů silná karta.)

## 🎤 Interview check — Díl 9

1. Why would an enterprise choose Azure OpenAI over the OpenAI API directly? (data residency, privátní síť, identity, kvóty)
2. Container Apps vs AKS vs a VM — how do you choose for an LLM API?
3. Explain managed identity and why it beats API keys in config. What does DefaultAzureCredential do locally vs in the cloud?
4. How does your GitHub → Azure deployment authenticate without long-lived secrets? (OIDC)
5. Scale-to-zero: trade-offs, and where you'd set min replicas for a customer-facing RAG API.
6. Walk me through a rollback after a bad deploy.

---
