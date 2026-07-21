## Plan: ACR and ACA Deployment Paths

Use Azure Container Registry cloud build to avoid Docker Desktop, then deploy the built image to Azure Container Apps via YAML or the Azure Portal. The main technical constraint is that the current application is terminal-interactive and waits on stdin, which Azure Container Apps will not provide to end users. Deployment is feasible for hosting the container process and logs, but not for interactive prompt entry unless the app is redesigned around HTTP, queue, or scheduled inputs.

**Steps**
1. Confirm deployment target and execution model. Decide whether the goal is only to host the current container in Azure, or to make the application actually usable by remote users. This decision blocks all later steps because the current entrypoint in `main.py` requires terminal input.
2. CLI path without Docker Desktop: use `az login`, `az account set`, create or reuse a resource group and ACR, then use `az acr build` to build directly in Azure from the local source tree. This avoids Docker Desktop entirely and is the recommended path for the current machine.
3. CLI deploy path to Container Apps: create or reuse a Container Apps managed environment, resolve placeholders in `app-config.yaml`, then create or update the Container App from the YAML. This depends on step 2 because the ACR image must exist first.
4. Portal-led path: use the Azure Portal to create or reuse ACR and the Container Apps environment, but still rely on ACR Tasks, GitHub-connected builds, or a prior `az acr build` for image creation because the Portal does not provide a practical local-folder-to-image workflow. This can run in parallel with step 2 conceptually, but one image build path must be chosen.
5. Secure registry and app secrets. Prefer managed identity and AcrPull role assignment over ACR username/password in YAML. Store Azure OpenAI settings as Container Apps secrets or Key Vault references instead of embedding resolved values in a committed YAML file. This depends on step 3 for the actual resource identities and names.
6. Validate deployment behavior after release. Check Container App revision status, container start logs, and whether the app blocks waiting for stdin. If the goal is production usability rather than just container hosting, this step likely leads to a redesign decision.
7. If interactive remote usage is required, redesign the app surface. Replace terminal `input()` flow with one of: HTTP API, web UI, queue-triggered worker, or Container Apps Job input pattern. This is explicitly out of scope for the current deployment-only request, but it is the required next step for a usable Azure-hosted experience.

**Relevant files**
- `c:\azure-test\Dockerfile` — current container build definition; usable with ACR cloud build as-is.
- `c:\azure-test\app-config.yaml` — Container Apps YAML template; currently uses placeholder values and ACR username/password based registry auth.
- `c:\azure-test\main.py` — current application entrypoint; blocks on terminal stdin via `input()` and therefore is not interactively usable in Azure Container Apps.
- `c:\azure-test\.env` — local Azure OpenAI settings source; should not be uploaded directly into Azure resources.

**Verification**
1. Run `az acr build --registry <acr-name> --image multi-agent-app:<tag> .` and confirm the build completes successfully in ACR.
2. Run `az containerapp env create` or verify the target environment exists.
3. Resolve and apply the YAML using `az containerapp create --resource-group <rg> --name <app> --yaml <resolved-yaml>` or `az containerapp update --yaml <resolved-yaml>`.
4. Run `az containerapp show --resource-group <rg> --name <app> -o table` to confirm revision health.
5. Run `az containerapp logs show --resource-group <rg> --name <app> --follow` to confirm the container starts and observe that it waits for stdin if left unchanged.

**Decisions**
- Included: two deployment plans, one CLI-first without Docker Desktop and one Azure Portal-led path.
- Included: guidance for using `app-config.yaml` to deploy the container image into Azure Container Apps.
- Excluded: redesigning the app into a web or event-driven service.
- Excluded: direct image build from local source purely inside the Azure Portal, because that is not the practical supported workflow for this local project.
- Recommendation: use `az acr build` for image creation and either YAML-based CLI deployment or Portal image selection for Container Apps.

**Further Considerations**
1. Best registry authentication option: Option A is managed identity plus `AcrPull` role on ACR, which is preferred. Option B is ACR admin username/password in YAML, which is faster but weaker.
2. Best hosting model for this app: Option A is keep it as a locally interactive terminal app and do not deploy to ACA for end-user interaction. Option B is refactor it into an API or job before treating ACA as the primary runtime.
3. Best portal experience: Option A is connect ACR Tasks to a GitHub repo for build automation. Option B is use `az acr build` from this machine and use the Portal only for selecting the resulting image and managing the deployed app.