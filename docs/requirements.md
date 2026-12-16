# PayLink Requirements

## 1. Problem Summary

PayLink is an e-wallet solution designed to simplify everyday bill payments for electricity, water, mobile recharge, and internet services. Users can easily register, top up their accounts, check balances, review transaction histories, and pay service providers directly.

Beyond processing payments, PayLink handles fee calculations, resolves failed or delayed transactions, and sends automated alerts. The platform also includes dedicated operational tools for agents, administrators, and support teams to monitor activity and maintain secure, accurate service delivery.

## 2. Stakeholders

- Customer
- Agent
- Admin
- Support Employee
- Biller / Service Provider

## 2. Stakeholders

1. **Customer:** Creates an account, funds their e-wallet, pays bills, and tracks transaction history.
2. **Agent:** Assists customers by depositing cash into wallets and processing bill payments on their behalf.
3. **Admin:** Manages billers and services, and configures transaction limits and service fees.
4. **Support Employee:** Searches payment records, views transaction history, manages account blocks, and approves refund requests.
5. **Biller / Service Provider:** Receives payment requests from the platform and processes customer bill payments.

## 3. User Stories

### US-01: Customer Registration

**Related Requirement:** FR-1
**Priority:** Must
**Given** a customer does not have an account,
**When** the customer completes the registration process,
**Then** the system creates a new account and assigns the Basic verification level.

### US-02: Upgrade Customer Account

**Related Requirement:** FR-2
**Priority:** Should
**Given** a customer has a Basic account,
**When** the customer completes the verification process,
**Then** the system upgrades the account to Verified and increases the transaction limits.

### US-03: View Wallet Balance and Transaction History

**Related Requirement:** FR-3
**Priority:** Must
**Given** a customer has an account,
**When** the customer opens their wallet,
**Then** the system displays the available balance, held balance, and transaction history.

### US-04: Customer Can Top Up the Wallet

**Related Requirement:** FR-4
**Priority:** Must
**Given** a customer has an account and a wallet,
**When** the customer tops up their wallet using a card or through an agent,
**Then** the system adds the amount to the customer's wallet balance.

### US-05: Record Wallet Transactions

**Related Requirement:** FR-5
**Priority:** Must
**Given** a customer has a wallet,
**When** the wallet balance changes,
**Then** the system records the transaction in the ledger and calculates the balance from the ledger entries.

### US-06: Manage Billers and Services

**Related Requirement:** FR-6
**Priority:** Must
**Given** an admin has an account,
**When** the admin adds, edits, or disables a biller or service,
**Then** the system saves the changes.

### US-07: View Biller List

**Related Requirement:** FR-7
**Priority:** Must
**Given** a customer has an account,
**When** the customer views the list of billers,
**Then** the system displays the required information for each service.

### US-08: Check Bill Details

**Related Requirement:** FR-8
**Priority:** Must
**Given** a customer selects a biller and enters the required information,
**When** the customer requests a bill inquiry,
**Then** the system displays the bill amount, service fee, and total amount before payment.

### US-09: Pay a Bill

**Related Requirement:** FR-9
**Priority:** Must
**Given** a customer has enough money in their wallet,
**When** the customer confirms the bill payment,
**Then** the system processes the payment using the wallet balance.

### US-10: Prevent Duplicate Payments

**Related Requirement:** FR-10
**Priority:** Must
**Given** a payment request has already been processed,
**When** the customer sends the same request with the same idempotency key,
**Then** the system returns the original payment result without processing it again.

### US-11: Manage Payment Status

**Related Requirement:** FR-11
**Priority:** Must
**Given** a payment has a current status,
**When** a payment event occurs,
**Then** the system changes the payment status only to an allowed next status.

### US-12: Hold Wallet Funds

**Related Requirement:** FR-12
**Priority:** Must
**Given** a customer has enough money in their wallet,
**When** the customer makes a payment,
**Then** the system holds the payment amount before sending the request to the biller and releases the held amount if the payment fails.

### US-13: Handle Payment Timeout

**Related Requirement:** FR-13
**Priority:** Must
**Given** a payment request has been sent to a biller,
**When** the biller does not respond within the allowed time,
**Then** the system changes the payment status to Unknown and checks the payment again according to the retry rules.

### US-14: Handle Biller Callbacks

**Related Requirement:** FR-14
**Priority:** Must
**Given** the system has received a payment request from TopUpNet,
**When** TopUpNet sends a payment callback,
**Then** the system updates the payment status and ignores duplicate callbacks.

### US-15: Support Different Billers

**Related Requirement:** FR-15
**Priority:** Must
**Given** customers need to pay bills from different service providers,
**When** customers use the PayLink system,
**Then** the system supports at least three billers: ElectroCo, AquaCo, and TopUpNet, using their different formats.

### US-16: Calculate Service Fees

**Related Requirement:** FR-16
**Priority:** Must
**Given** a customer wants to pay a bill,
**When** the system calculates the service fee,
**Then** the system applies the correct fee rules, including any active promotion.

### US-17: Agent Pays on Behalf of Customer

**Related Requirement:** FR-17
**Priority:** Should
**Given** an agent has an account and a customer wants to pay a bill,
**When** the agent completes the payment on behalf of the customer,
**Then** the system adds the agent's commission to their wallet after the payment is completed.

### US-18: Check Payment Limits

**Related Requirement:** FR-18
**Priority:** Must
**Given** a customer wants to make a payment,
**When** the payment exceeds the single-payment limit or daily limit,
**Then** the system rejects the payment and displays the reason.

### US-19: Block Account After Too Many Payments

**Related Requirement:** FR-19
**Priority:** Should
**Given** a customer has made five payments within 60 seconds,
**When** the customer makes another payment within the same 60-second period,
**Then** the system blocks the account for 10 minutes.

### US-20: Search Payment History

**Related Requirement:** FR-20
**Priority:** Must
**Given** a support employee has access to the system,
**When** the employee searches for a payment using its reference number,
**Then** the system displays the full payment history.

### US-21: Manage Customer Account Status

**Related Requirement:** FR-21
**Priority:** Should
**Given** a support employee has access to the system,
**When** the employee blocks or unblocks a customer account,
**Then** the system updates the account status.

### US-22: Send Payment Notifications

**Related Requirement:** FR-22
**Priority:** Must
**Given** a customer has made a payment,
**When** the payment is completed or fails,
**Then** the system sends an SMS and a push notification to the customer.

### US-23: Retry Failed Notifications

**Related Requirement:** FR-23
**Priority:** Should
**Given** a notification fails to send,
**When** the system retries sending the notification,
**Then** the system retries three times and marks the notification as undelivered if all attempts fail.

### US-24: Update Fees and Limits

**Related Requirement:** FR-24
**Priority:** Should
**Given** an admin has access to the system,
**When** the admin changes service fees or transaction limits,
**Then** the system saves the new values without requiring a redeployment.

### US-25: Record Audit Logs

**Related Requirement:** FR-25
**Priority:** Must
**Given** a money movement or admin action takes place,
**When** the action is completed,
**Then** the system records the action in the audit log.

### US-26: Generate Daily Reconciliation Report

**Related Requirement:** FR-26
**Priority:** Should
**Given** PayLink has recorded the daily payment transactions,
**When** the system receives the daily settlement file from a biller,
**Then** the system compares the settlement file with the recorded transactions and reports any differences for support to review.

### US-27: Request a Refund

**Related Requirement:** FR-27
**Priority:** Could
**Given** a customer has a completed payment,
**When** the customer requests a refund,
**Then** the system sends the refund request to the support employee for approval.

### US-28: View Daily Transaction Reports

**Related Requirement:** FR-28
**Priority:** Could
**Given** an admin has an account,
**When** the admin opens the daily report,
**Then** the system displays the daily totals of payments, fees earned, commissions paid, and failures for each biller.

## 4. Non-functional requirements

### NFR-01: Correctness

**Priority:** Must
The system must prevent double charges and negative wallet balances. Concurrency and duplicate payment tests must result in zero double charges and zero negative balances.

### NFR-02: performance

**Priority:** Must
The system must process 100 payments per second continuously for one minute when interacting with the mock billers.

### NFR-03: Resilience

**Priority:** Must
The system must continue processing payments through available mock billers even if one mock biller becomes unavailable.

### NFR-04: Modifiability

**Priority:** Should
The system should allow adding a new biller by modifying only the Biller Integration module and configuration, without changing other modules.

### NFR-05: Auditability

**Priority:** Must
The system must record 100% of mony movement in an audit log including who performed each movement, when it happened, and why.

### NFR-06: Testability

**Priority:** Should
The system should achieve at least 70% line coverage on domain logic, measured in the CI pipeline.

## 5. Ambiguities & Decisions

### Q1: What should happen if a biller does not respond within the timeout?

To prevent duplicates, the system keeps the payment as Unknown and rechecks the original request after 1, 5, and 15 minutes—updating the status to Completed or Failed (and releasing held funds) once the biller confirms.

### Q2: How can PayLink prevent duplicate bill payments?

The system must prevent duplicate payments using an idempotency key, returning the original result for repeated requests with the same key instead of reprocessing or recharging the customer.

### Q3: What should happen if two payments arrive at the same time and the wallet balance covers only one?

The system shall process only one concurrent payment, reject the rest, and reserve funds safely to avoid negative balances.

### Q4: What should happen if the biller sends the same successful payment callback twice?

The system must process the payment confirmation only once. Duplicate callbacks must be ignored and logged.

### Q5: How can PayLink support adding a new biller without affecting existing modules?

The system should allow adding a new biller through a separate integration and configuration, without modifying existing modules.
