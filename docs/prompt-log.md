# Prompt Log

| Date | Author | Stage | Tool and model | Prompt | Summary of answer | Verdict |
|------|--------|-------|----------------|--------|-------------------|---------|
| 2026-12-06 | Sohila | DevOps | Claude | "Role: DevOps engineer. Context: PayLink backend, FastAPI, PostgreSQL. Task: give me a Dockerfile, docker-compose with app and db, and a GitHub Actions workflow that builds, lints and tests. Output: file contents with an explanation of each line." | Gave a Dockerfile, a compose file with a db healthcheck and depends_on, and a CI workflow. | Accepted with fixes: the content was correct, but I had to rename DockerFile to Dockerfile and fill the empty files before `docker compose up --build` worked (GET /health returned 200). |
| 2026-12-06 | Sohila | DevOps | Claude | "Give me the commands to create the virtual environment and run the tests." | Gave Linux commands (`source .venv/bin/activate`, `type nul`) and said the install succeeded when pip had printed no install lines. | Fixed: I am on Windows PowerShell, so `source` failed. The install had not actually happened because the requirements files were empty. I re-asked stating "Windows PowerShell, Python 3.14" and got `.venv\Scripts\Activate.ps1`. |
| 2026-12-06 | Sohila | Testing | Claude | "Run uvicorn, pytest and ruff for the project." | Gave direct commands like `uvicorn app.main:app`. | Fixed: Windows Application Control blocked `uvicorn.exe`. I re-asked mentioning the policy and used `python -m uvicorn`, `python -m pytest` and `python -m ruff` instead. |
| 2026-12-18 | Sohila | DevOps and Reconciliation | GitHub Copilot (Auto) | "ساعدني لتحقيق ذلك" (context: finish the Phase 2 C responsibilities from the student brief) | Fixed Ruff violations and moved the fee calculator into the application package; implemented CSV reconciliation checks and tests, added RabbitMQ and health checks to Compose, and documented architecture and deployment trade-offs. | Fixed: 18 tests and Ruff pass. Compose runtime could not be verified because the local Docker installation has no Compose plugin. Coverage enforcement, mock billers, database migrations, and persistent deployment remain incomplete. |
| 2026-12-08 | Asmaa | Design | Claude Sonnet 5.5 | Original prompt: see [P1](#p1-original-prompt) | Generated the 6 design-pack diagrams (use case, class, state, 2 sequences, ER) as PlantUML source files | Fixed: (1) the PaymentStatus enum in the class diagram used FUNDS_HELD / SENT_TO_BILLER while the state diagram used FundsHeld / SentToBiller, so the state names were inconsistent; unified all 8 names. (2) The "pay a bill" sequence set the payment status directly in the DB instead of calling the Payment methods defined in the class diagram (markFundsHeld, complete, ...); changed it to call those methods. |
| 2026-12-08 | Asmaa | Design | Claude Sonnet 5.5 | Improved structured prompt (role, context, task, constraints, output format): see [P2](#p2-structured-prompt) | TODO: write 2 lines after running P2 | TODO: Accepted or Fixed, with the reason (check state names, method names, multiplicities, Decimal for money, no stored balance in Wallet) |
| 2026-12-18 | Asmaa | Tests (fees) | Claude | Structured prompt: role, brief rules, asked for failing pytest tests for fee rules first | Tests used `D("100")`; code used `typing.Callable` | Fixed: ruff FURB157 and import order failed CI. Integer amounts became `D(100)`, `Callable` moved to `collections.abc`. Fractional amounts stay strings (`D("2.50")`) so no float enters |
| 2026-12-18 | Asmaa | Code (billers) | Claude | Asked for Adapter + Factory for ElectroCo, AquaCo, TopUpNet from the brief's contract | Adapters used invented endpoints and field names (`/bills/{meter}`, `AmountDue`, `E101`) | Fixed: the team's real mocks use `POST /bills/inquire`, `amount_piasters`, `/soap/payment`, `WATER-REFUSED`. Adapters rewritten against the real mock code |
| 2026-12-18 | Asmaa | Debugging | Claude | Pasted CI error about `app.billers.factory` not found | First diagnosis blamed import order, which was wrong | Rejected: real cause was the file saved as `factory.p` (missing `y`), found from a screenshot of the file tree |
| 2026-12-18 | Asmaa | Tests (coverage) | Claude | Pasted CI coverage report (65%, required 70%) | Billers had 0% coverage. AI added tests with `httpx.MockTransport` | Accepted after a fix: duplicated factory tests were pasted twice (ruff F811), one copy removed |
| 2026-12-18 | Asmaa | Code (notifications) | Claude | Asked for Observer + 3 retries then UNDELIVERED | First version invented its own `EventBus` and `send(channel, user_id, text)` | Fixed: repo already had `NotificationService(ABC)` with `send(user_id, channel, message) -> bool` and a shared `EventBus` protocol. Rewritten to implement that contract and handle `PaymentCompleted` / `PaymentFailed` events (`wallet_id`, no `reference`) |
| 2026-12-18 | Asmaa | Lint | Claude | Pasted ruff BLE001 on `except Exception` | AI suggested `# noqa: BLE001` | Accepted with reason: any provider error must trigger a retry (hard case 5), so the broad catch is deliberate and documented |
| 2026-12-18 | Asmaa | Code (hard case 6) | Claude | Asked how to log ignored duplicate callbacks | Patch pasted with wrong indentation in `app/main.py` (14 vs 16 spaces), 9 syntax errors | Fixed: replaced the whole function instead of editing lines |
| 2026-12-18 | Asmaa | Review of teammate code | Claude | Pasted mock server code and asked what is missing for the hard cases | AI found: ElectroCo mock has no delay, AquaCo inquiry returns empty XML, refusal only triggered by the word `failure` | Accepted: fixes opened in a separate PR `fix/mock-billers` |
 
## P1 Original prompt
 
```text
الـDesign.
 
المطلوب منك، كملفات نصية في docs/design/ بـMermaid أو PlantUML (مش صور):
 
1. State diagram لدورة حياة الدفع (الجدول جاهز في الـPDF قسم 2.5)، ابدئي بيه لأنه الأسهل
2. ER diagram لقاعدة البيانات (10 جداول على الأقل)
3. Class diagram (لازم يبين الـavailable balance والـheld balance في الـWallet)
4. Sequence diagram لـ"دفع فاتورة"
5. Sequence diagram لـ"refund لدفع فاشل"
6. Use-case diagram
 
مهم: الـdiagrams لازم تكون متسقة مع بعض (نفس أسماء الـclasses والـstates)، وبتتحاسب على كده.
 
إزاي: اطلبي من الـAI يولّدها ثم صححيها. راجعيها في mermaid.live قبل ما ترفعي.
```
 
(Attached: PayLink Year Work Project - Student Brief.pdf)
 
## P2 Structured prompt
 
```text
# ROLE
You are a senior software architect and UML specialist who writes
diagram-as-code (PlantUML) for backend systems.
 
# CONTEXT
I am part of a student team building PayLink, a bill-payment and wallet
backend (similar to Fawry). Customers pay utility bills (electricity,
water, mobile, internet) from a digital wallet. Billers are ElectroCo,
AquaCo, TopUpNet and NetCo.
Modules: Accounts and Wallet, Biller Catalog, Payment Processing,
Biller Integration, Fees and Commissions, Notifications, Fraud Checks,
Reconciliation.
Payment life cycle (exactly these 8 states and no other transitions):
- Initiated -> FundsHeld (fraud checks pass and funds sufficient)
- Initiated -> Rejected (fraud check fails or funds insufficient)
- FundsHeld -> SentToBiller (request sent to biller)
- SentToBiller -> Completed (biller confirms)
- SentToBiller -> Failed (biller refuses)
- SentToBiller -> Unknown (no answer within 10 s)
- Unknown -> Completed (biller later confirms)
- Unknown -> Failed (biller later refuses or reconciliation finds nothing)
- Failed -> Refunded (hold released to the wallet)
Completed, Rejected and Refunded are final. Unknown is never refunded
automatically.
The wallet has an available balance and a held balance, both computed from
ledger entries (a balance is never stored or overwritten directly).
 
# TASK
Generate the design pack for this system, as six separate diagrams:
1. State diagram of the payment life cycle (start with this one).
2. ER diagram of the database (at least 10 tables).
3. Domain class diagram (Wallet must show available and held balance).
4. Sequence diagram: "Pay a bill".
5. Sequence diagram: "Refund a failed payment".
6. Use case diagram.
 
# CONSTRAINTS
- Consistency is graded: the same class names, state names, and method
  names must appear in every diagram where they are relevant.
- All money values use Decimal, never float.
- Wallet has no stored balance column or field.
- Show multiplicities on every association in the class diagram.
- Sequence diagrams must call methods that exist in the class diagram.
- Do not invent states or transitions beyond the list above.
 
# OUTPUT FORMAT
- PlantUML code only, one code block per diagram, each starting with
  @startuml and ending with @enduml.
- One file name suggestion per block (e.g. docs/design/03-payment-state.puml).
- No explanations before or after the code.
```


| 2026-12-08 | Elzahraa | Requirements | ChatGPT | "Act as a software requirements analyst. Explain how to write User Stories using the Given/When/Then format for the PayLink project. Help me understand the functional requirements, review my User Stories, and correct any misunderstandings or mistakes." | Explained the User Story structure and helped write and review the acceptance criteria, ensuring that each story matched its related functional requirement. | Fixed: Discussed the suggestions with AI and refined the User Stories when their wording or understanding of a functional requirement was incorrect.


| 2026-12-10 | Elzahraa | Requirements | ChatGPT | "I collected questions and unclear scenarios from my team about the PayLink requirements. Help me organize them into clear questions and answers, explain the proposed decisions, and check whether they match the project brief." | Organized the team's questions into a question-and-answer format and helped explain the decisions for unclear scenarios. | Fixed: One initial explanation was incorrect. Discussed the scenario with AI and refined the answer to match the project requirements.

