# CertiSeva

**Case Study 138 — Online Application for Domicile and Income Certificates at a Tehsil Office**

**Daksh Ranjan Srivastava**  
**Roll No. 150096725087**  
**BTECH CSE 2025-2029**

CertiSeva is a local academic demonstration of a tehsil certificate service. A citizen or authorised service centre can submit an application, attach evidence and simulate a fee payment. An assigned Talathi verifies the case, a Tehsildar records the decision, and an approved application can receive a digitally signed PDF. A citizen can track the case without signing into the officer portal. The district collector can review workload and audit data.

[Consolidated report](documentation/CertiSeva_Final_Report.pdf) · [Presentation](presentation/CertiSeva_Presentation.pdf) · [Installation](#start-locally) · [Demonstration](#demonstration-walkthrough) · [Diagrams](#diagrams) · [Test evidence](#test-evidence)

## What the project demonstrates

| Project objective | How CertiSeva implements it |
|---|---|
| Make the service available online | Domicile and income application forms, drafts, evidence uploads, acknowledgements, and public tracking by reference and tracking code |
| Support assisted access | Service-centre accounts capture consent and can manage the applications they submit |
| Keep officer responsibilities separate | The Talathi reviews assigned cases and records verification or a recommendation. The Tehsildar records the final decision and issues approved certificates |
| Handle incomplete or disputed applications | Correction requests include a reason. The original submitter can correct the case and resubmit it without starting a second application |
| Issue verifiable demonstration certificates | The signing worker generates a PDF and a detached Ed25519 signature. The public portal checks the stored certificate or the exact uploaded PDF bytes |
| Provide operational oversight | The collector dashboard shows local counts, staff workload, overdue cases, audit events, and a CSV export |

Use synthetic data and evidence. Payment outcomes are simulated, and issued PDFs are marked as academic demonstration documents.

## Start locally

Python 3.11 is the tested runtime. Create a virtual environment from the extracted project root. FastAPI serves the frontend and the API on the same port. The application requires no separate frontend dev server.

### Windows PowerShell

~~~powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r backend\requirements.txt
Set-Location backend
..\.venv\Scripts\python -m uvicorn app.main:app --port 8000
~~~

### macOS or Linux

~~~bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
cd backend
../.venv/bin/python -m uvicorn app.main:app --port 8000
~~~

Open the [CertiSeva portal](http://127.0.0.1:8000/) or [interactive API documentation](http://127.0.0.1:8000/docs) while the server is running. Startup creates the SQLite schema and seeds the demo accounts by default. The first signing operation creates local key material beside the database.

### Docker Compose

From the project root:

~~~bash
docker compose up --build
~~~

Open the same local portal URL. Stop the service with <code>docker compose down</code>. The named volume holds the database and signing keys. Docker is provided as an alternate setup path. The recorded execution evidence uses the local Python setup on Windows.

### Configuration

The [environment example](.env.example) lists optional settings. Copy it to <code>backend/.env</code> and add <code>--env-file .env</code> to the Uvicorn command above when running from <code>backend</code>.

| Setting | Default | Effect |
|---|---|---|
| <code>CERTISEVA_SEED</code> | <code>1</code> | Seeds the five local accounts on startup |
| <code>CERTISEVA_DATA</code> | <code>backend/data</code> | Directory for SQLite and generated signing keys |
| <code>CERTISEVA_BASE_URL</code> | <code>http://127.0.0.1:8000</code> | Base URL used in certificate QR links |
| <code>CERTISEVA_DEMO_FEE</code> | <code>30</code> | Labelled simulated fee in rupees |
| <code>CERTISEVA_MIN_RESIDENCE</code> | <code>5</code> | Minimum completed residence years for the academic domicile rule |
| <code>CERTISEVA_HOLIDAYS</code> | Empty | Comma-delimited <code>YYYY-MM-DD</code> dates excluded from working-day calculations |
| <code>CERTISEVA_PDF_PYTHON</code> | Backend Python | Optional alternate Python executable for the PDF worker |
| <code>CERTISEVA_PDF_FONT</code> | Automatic | Optional path to a TrueType font for certificate output |

For a fresh demonstration, stop the server and restart it with <code>CERTISEVA_DATA</code> pointing to a new directory. Preserve the existing database and keys together if you want to retain and verify earlier certificates.

## Demonstration walkthrough

### Sign in

All five seeded accounts share the local password **CertiSeva-Demo!138**.

| Role | Login | Main workspace |
|---|---|---|
| Citizen | <code>citizen@certiseva.example</code> | Applications, corrections, receipts, and certificate download |
| Service centre operator | <code>centre@certiseva.example</code> | Assisted applications and consent |
| Talathi | <code>talathi@certiseva.example</code> | Assigned verification queue |
| Tehsildar | <code>tehsildar@certiseva.example</code> | Final decision and issuance |
| Collector or administrator | <code>admin@certiseva.example</code> | Workload, staff accounts, audit trail, and CSV |

New citizen registration shows a one-time local recovery code. Staff created through the collector dashboard also receive a recovery code at account creation.

### Issue and verify a certificate

1. **Citizen.** Start a domicile application for a synthetic applicant. Enter six completed residence years, attach synthetic identity, address, and residence evidence, accept the declaration, and submit.
2. **Payment.** Try a pending or failed simulated payment, then complete a successful attempt. Save the application reference, tracking code, and receipt.
3. **Talathi.** Open the assigned case, start verification, confirm the evidence review, verify it, and forward it. For the correction path, request a correction with a reason and resubmit from the original applicant account.
4. **Tehsildar.** Approve the forwarded case, then run the sign-and-issue action. A signing failure moves the case to Signature Pending and allows the Tehsildar to retry.
5. **Citizen.** Download the signed PDF from the issued case. Open its QR link or enter the certificate number on the public verification screen. Upload the original downloaded PDF to check the exact bytes.
6. **Collector.** Review the workload, ageing, and audit panels. Export the local report as CSV.

For a rejection example, create a separate case with four completed residence years, record a Talathi recommendation with a reason, and complete the final rejection as Tehsildar. For an assisted case, use the service-centre account and record applicant consent before saving.

[Citizen application](screenshots/04-citizen-application.png) · [Acknowledgement](screenshots/05-acknowledgement.png) · [Talathi verification](screenshots/06-talathi-verification.png) · [Tehsildar approval](screenshots/07-tehsildar-approval.png) · [Public verification](screenshots/08-public-verification.png) · [Collector dashboard](screenshots/10-collector-dashboard.png)

## Architecture and implementation

CertiSeva is a modular monolith. Static HTML, CSS, and native JavaScript modules call the same-origin FastAPI API. Pydantic validates input, SQLAlchemy manages SQLite access, and role and case-state checks run on the server. A separate local worker generates and signs certificate bytes. This keeps signing key access out of the officer-facing request code.

| Component | Responsibility |
|---|---|
| [Browser UI](frontend/index.html) | Forms, status views, accessibility controls, and role dashboards |
| [HTTP API](backend/app/main.py) | Application data, document intake, simulated payments, receipt access, public verification, and administrative reports |
| [Authentication](backend/app/auth.py) | Accounts, salted scrypt password hashing, session management, and local recovery |
| [Domain rules](backend/app/domain.py) | Accepted evidence, demo eligibility rules, upload-size limits, and working-day calculations |
| [Case workflow](backend/app/workflow.py) | Role- and state-gated transitions, Talathi assignment, and audit events |
| [Storage](backend/app/storage.py) | Local schema and persisted relationships |
| [Certificate adapter](backend/app/certificates.py) and [signing worker](backend/app/signing_worker.py) | PDF generation, detached signing, QR links, and verification |

The payment endpoint tracks payment outcomes independently of the case state. Repeating a successful payment request does not create a second completed payment for the same case. Public verification can check the stored PDF by certificate number or verify a supplied file against the stored signature.

## Diagrams

Open the [diagrams folder](diagrams/) for the PDF and SVG exports. The five UML figures also have PlantUML source files, and [the renderer](diagrams/render_diagrams.py) produces the report figures.

### Edit a diagram

- **Change the UML model.** Open the matching PlantUML source in a text editor or a PlantUML editor. For example, [04_Activity.puml](diagrams/04_Activity.puml) defines decisions and role lanes, and [05_State.puml](diagrams/05_State.puml) defines states, transitions, and guards. Export the revised diagram to SVG or PNG. PlantUML arranges the model automatically, so its layout may differ from the report figure.
- **Keep the report's layout and colors.** Edit the matching figure definition in [render_diagrams.py](diagrams/render_diagrams.py). The activity and state figures use explicit box and arrow coordinates. From the project root, install Matplotlib in your virtual environment and rerun the renderer.
- **Make a visual-only edit.** Open the matching SVG in a vector editor that preserves objects and text. Export the result as PNG for the Word figure or PDF for a standalone copy.
- **Refresh the report.** In the editable Word report and the corresponding deliverable, select the figure and choose **Picture Format → Change Picture**. Export a new PDF and update the standalone figure files to match. The report embeds its figures.

~~~powershell
.\.venv\Scripts\python -m pip install matplotlib
.\.venv\Scripts\python diagrams\render_diagrams.py
~~~

### System views

![CertiSeva system architecture](diagrams/10_Architecture.png)

![Entity-relationship diagram](diagrams/11_ERD.png)

![Local deployment and signing worker](diagrams/12_Deployment.png)

![Context-level data-flow diagram](diagrams/13_DFD_Context.png)

![Level 1 data-flow diagram](diagrams/14_DFD_Level_1.png)

### UML views

![Use case diagram for citizens, operators, officers, and collectors](diagrams/01_Use_Case.png)

![Class diagram for application records and domain services](diagrams/02_Class.png)

![Sequence diagram for applying for and receiving a certificate](diagrams/03_Sequence.png)

![Activity diagram showing roles, exceptions, and retry paths](diagrams/04_Activity.png)

![Application state diagram](diagrams/05_State.png)

### Planning and analysis views

![Activity-on-node dependency network with the critical path highlighted](diagrams/06_Network.png)

![Baseline Gantt chart with milestones](diagrams/07_Gantt.png)

![Verification capacity and visit targets](diagrams/08_Capacity.png)

![Probability and impact risk matrix](diagrams/09_Risk_Matrix.png)

## Case-study results

| Measure | Result |
|---|---|
| Critical path | A → D → E → F → G → H |
| Project duration | 12 weeks |
| Planning deadline | 16 weeks as an approximation of four months, leaving about 4 weeks of allowance |
| Noncritical total float | B and C each have 1 week of total float on the same branch |
| Monthly verification capacity | 14 Talathis × 20 reviews per day × 22 working days = 6,160 |
| Planning demand and surplus | 5,500 applications per month, leaving 660 review slots |
| Planned verification utilisation | 89.29% |
| Capacity with 12 Talathis | 5,280 monthly reviews, a shortfall of 220 against demand |
| Citizen visits | Baseline of 3.2 visits per applicant, with a target of one or fewer |
| Issuance target | Seven working days, subject to pilot measurement |

The capacity estimate covers the Talathi verification step. It assumes the supplied staffing, attendance, productivity, and working days. Applicant corrections, arrivals in peaks, Tehsildar approval, and signing can affect end-to-end turnaround.

Follow the calculations in the [scheduling workbook](spreadsheets/CertiSeva_Scheduling.xlsx) and the [capacity workbook](spreadsheets/CertiSeva_Capacity.xlsx).

## Test evidence

The recorded baseline passed **34 API tests**, and the selected post-baseline run passed **5 tests**. Chromium completed the citizen-to-issuance journey and checked the public home page at four viewport widths. Backend statement coverage was **80.80%**. The signing worker was exercised through the issuance path, outside the line-coverage instrumentation. Three confirmed defects were corrected, producing **2.918 defects per KLOC** and **100% observed defect removal efficiency** within the recorded academic test window.

- [Test plan and evidence](deliverables/05_Test_Plan_and_Evidence/Test_Plan_and_Evidence.pdf) describes the boundary tests, eligibility partitions, decision rules, defect log, and metric calculations.
- [Baseline pytest results](tests/reports/pytest.txt), [post-baseline results](tests/reports/post-baseline.txt), and [browser results](tests/reports/browser.txt) record execution.
- [Coverage XML](tests/reports/coverage.xml) and [quality metrics JSON](tests/reports/metrics.json) contain the underlying figures.

To rerun the backend tests on Windows, use the virtual environment created above and run from <code>backend</code>:

~~~powershell
..\.venv\Scripts\python -m pip install -r requirements-test.txt
..\.venv\Scripts\python -m pytest -q -s --cov=app --cov-report=term-missing tests
~~~

For browser automation, install Playwright and Chromium in a separate Node environment, start the backend, and run <code>node tests/browser.cjs</code> from the project root. Set <code>CERTISEVA_PLAYWRIGHT</code> to the installed Playwright package path if it is outside the project. <code>CERTISEVA_BROWSER</code> can point to an existing Chromium executable. Use a clean demo data directory to reproduce the browser evidence. On a host with blocked loopback connections, the recorded bridge mode uses <code>CERTISEVA_BROWSER_BRIDGE=1</code> with <code>CERTISEVA_APP_PYTHON</code> set to the backend Python executable.

## Reports and project files

| Deliverable | PDF | Editable source |
|---|---|---|
| Consolidated report | [PDF](documentation/CertiSeva_Final_Report.pdf) | [Word](documentation/CertiSeva_Final_Report.docx) |
| Software Requirements Specification | [PDF](deliverables/01_SRS/SRS.pdf) | [Word](deliverables/01_SRS/SRS.docx) |
| UML package | [PDF](deliverables/02_UML_Package/UML_Package.pdf) | [Word](deliverables/02_UML_Package/UML_Package.docx) |
| Project plan | [PDF](deliverables/03_Project_Plan/Project_Plan.pdf) | [Word](deliverables/03_Project_Plan/Project_Plan.docx) |
| Capacity analysis | [PDF](deliverables/04_Capacity_Analysis/Capacity_Analysis.pdf) | [Word](deliverables/04_Capacity_Analysis/Capacity_Analysis.docx) |
| Test plan and evidence | [PDF](deliverables/05_Test_Plan_and_Evidence/Test_Plan_and_Evidence.pdf) | [Word](deliverables/05_Test_Plan_and_Evidence/Test_Plan_and_Evidence.docx) |
| Risk register and closure note | [PDF](deliverables/06_Risk_Register_and_Closure/Risk_Register_and_Closure.pdf) | [Word](deliverables/06_Risk_Register_and_Closure/Risk_Register_and_Closure.docx) |
| Presentation | [PDF](presentation/CertiSeva_Presentation.pdf) | [PowerPoint](presentation/CertiSeva_Presentation.pptx) |

Supporting material includes the [operations guide](documentation/User_Installation_and_Operations_Guide.pdf), the [requirements traceability workbook](spreadsheets/CertiSeva_Requirements_Traceability.xlsx), the [testing workbook](spreadsheets/CertiSeva_Testing.xlsx), the [risk workbook](spreadsheets/CertiSeva_Risk_Register.xlsx), and the [linked references](documentation/References.md).

~~~text
CertiSeva/
├── backend/        FastAPI application, persistence, signer, and pytest suite
├── frontend/       Static pages, browser modules, styles, and localisation
├── tests/          Browser runner and recorded execution evidence
├── deliverables/   Six academic deliverables
├── diagrams/       UML, architecture, schedule, capacity, and risk figures
├── documentation/ Report, reference links, and operations guides
├── spreadsheets/   Formula-driven analysis workbooks
├── screenshots/    Browser captures and an illustrative certificate PDF
└── presentation/   Editable slides and PDF export
~~~

## Demonstration scope

Eligibility values, simulated payments, and signing keys are local academic settings. The PDF signature is detached and is verified by CertiSeva. The portal supports selected navigation, form labels, and status text in English, Marathi, and Hindi. Some public, administrative, and error messages remain in English. Real applicants, production signing credentials, online payment integration, and pilot service-level measurements are outside this local implementation.
