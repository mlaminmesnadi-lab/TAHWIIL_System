# TAHWIL Inter-Agent Transfer Protocol (`Cycle00`)

This document defines the structured message schemas for the **TAHWIL** medical referral and patient transfer coordination protocol in `Cycle00`. Field names and data structures align with [Input_Output_Schemas .py](../data/Input_Output_Schemas%20.py), [functions.py](../tahwil/functions.py), and [hospitals_db.py](../tahwil/hospitals_db.py).

---

## 0. Common Message Envelope (Shared Header)

Every protocol message carries the following envelope fields (either at top level or under an `envelope` object) for routing, traceability, and idempotency.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `message_id` | `string` (UUID) | Yes | Unique UUIDv4 per message | Unique identifier for this message instance. |
| `transfer_id` | `string` | Yes | Format: `TRF-YYYYMMDD-XXXX` | Correlation ID linking all messages for a single patient transfer workflow. |
| `in_reply_to` | `string` (UUID) \| `null` | Conditional | Must reference an existing `message_id` | `message_id` of the message being answered, refused, confirmed, or cancelled (`null` for initial `TRANSFER_REQUEST`). |
| `message_type` | `string` (enum) | Yes | `TRANSFER_REQUEST`, `OFFER`, `REFUSAL`, `CLINICAL_QUESTION`, `ANSWER`, `RESERVATION`, `CONFIRMATION`, `CANCELLATION` | Discriminator identifying the payload schema. |
| `sender_id` | `string` | Yes | e.g., `AGENT-TAHWIL`, `H-01`, `H-02` | Identifier of the sending hospital or coordination agent. |
| `recipient_id` | `string` | Yes | e.g., `H-01`, `H-02`, `AGENT-TAHWIL` | Identifier of the target hospital or coordination agent. |
| `timestamp` | `string` (ISO 8601) | Yes | UTC timestamp, e.g. `2026-11-29T14:45:00Z` | Exact creation time of the message. |
| `protocol_version` | `string` | Yes | `"1.0"` | Version of the TAHWIL message protocol. |

---

## 1. Transfer Request (`TRANSFER_REQUEST`)

Initiated by the referring hospital or coordination agent (`AGENT-TAHWIL`) to request bed placement and clinical acceptance for a patient.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `patient_id` | `string` | Yes | Non-empty, e.g., `"P-99887"` | Unique patient identifier from the referring record. |
| `origin_hospital_id` | `string` | Yes | Must match a valid `hospital_id` (e.g., `"H-01"`) | Identifier of the referring/sending facility. |
| `required_specialty` | `string` | Yes | e.g., `"ICU"`, `"Emergency"`, `"Cardiology"` | Target medical department or specialty needed. |
| `vitals` | `object` | Yes | Keys: `respiratory_rate`, `spo2`, `spo2_scale`, `on_oxygen`, `systolic_bp`, `heart_rate`, `consciousness`, `temperature` | Structured vital signs matching `Input_Output_Schemas .py`. |
| `news2_assessment` | `object` | Yes | Output of `calculate_NEWS2`: `total_score` (`int`), `risk_level` (`"Low"` \| `"Low-Medium"` \| `"Medium"` \| `"High"`), `single_parameter_3_alert` (`bool`), `clinical_response` (`string`) | Objective clinical risk score computed prior to dispatch. |
| `sbar_context` | `object` | Yes | Keys: `situation`, `background`, `assessment`, `recommendation` (non-empty strings) | Clinical SBAR handoff summary. |
| `urgency_priority` | `string` (enum) | Yes | `"IMMEDIATE"`, `"URGENT"`, `"ROUTINE"` | Operational transfer priority derived from clinical risk. |
| `transport_mode_needed` | `string` (enum) | Yes | `"ALS_AMBULANCE"`, `"BLS_AMBULANCE"`, `"MOBILE_ICU"`, `"HELICOPTER"` | Level of ambulance/medical escort required during transit. |
| `response_deadline` | `string` (ISO 8601) | Yes | Must be `> timestamp` | Cutoff timestamp by which target hospitals should respond with an `OFFER`, `REFUSAL`, or `CLINICAL_QUESTION`. |
| `notes` | `string` \| `null` | No | Max 1000 chars | Optional operational or isolation precautions (e.g., infection control). |

---

## 2. Offer (`OFFER`)

Sent by a candidate receiving hospital to propose accepting the patient into a specified department.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `offer_id` | `string` | Yes | Format: `OFF-XXXX` | Unique identifier for this placement offer. |
| `hospital_id` | `string` | Yes | Valid `hospital_id` (e.g., `"H-02"`) | Identifier of the offering hospital. |
| `hospital_name` | `string` | Yes | Non-empty string | Human-readable name of the offering hospital. |
| `offered_department` | `string` | Yes | Must match or cover `required_specialty` | Department/ward offering capacity (e.g., `"ICU"`). |
| `available_beds` | `integer` | Yes | `>= 1` | Current vacant bed count in the offered department at offer time. |
| `estimated_transfer_time_minutes` | `integer` | Yes | `>= 0` | Estimated transit duration from origin to receiving hospital. |
| `receiving_clinician` | `string` | Yes | Non-empty string | Name or role ID of the on-call physician approving the offer. |
| `offer_conditions` | `array[string]` | No | e.g., `["REPEAT_SPO2_PRIOR_TO_DEPARTURE", "INTUBATION_TEAM_READY"]` | Optional clinical or logistical conditions attached to acceptance. |
| `offer_valid_until` | `string` (ISO 8601) | Yes | Must be `> timestamp` | Expiration time after which the offer is no longer guaranteed unless reserved. |

---

## 3. Refusal (`REFUSAL`)

Sent by a receiving hospital (or coordination agent) when a transfer request or offer cannot be accepted, using a **strict fixed list** of standardized refusal reasons.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `refusal_id` | `string` | Yes | Format: `REF-XXXX` | Unique identifier for this refusal record. |
| `hospital_id` | `string` | Yes | Valid `hospital_id` | Identifier of the hospital issuing the refusal. |
| `department` | `string` | Yes | e.g., `"ICU"`, `"Cardiology"` | Department that evaluated and refused the request. |
| `refusal_reason_code` | `string` (enum) | Yes | **Fixed list (see below)** | Standardized machine-readable reason code for refusing the transfer. |
| `refusal_details` | `string` \| `null` | Conditional | Required if additional clinical clarification is needed; max 500 chars | Brief human-readable explanation accompanying `refusal_reason_code`. |
| `alternative_specialty_suggested` | `string` \| `null` | No | e.g., `"Emergency"` | Optional alternative department if the requested one is unavailable. |
| `next_expected_availability` | `string` (ISO 8601) \| `null` | No | Must be `> timestamp` if provided | Optional estimate of when bed/staff capacity may reopen. |

### Fixed List of Allowed `refusal_reason_code` Values

| Code | Meaning |
| :--- | :--- |
| `NO_AVAILABLE_BEDS` | Target department currently has `available_beds == 0`. |
| `SPECIALTY_UNAVAILABLE` | Hospital does not operate the requested medical specialty. |
| `DEPARTMENT_STATUS_CLOSED` | Department exists but is closed/suspended (not `Active`). |
| `EQUIPMENT_UNAVAILABLE` | Required life-support or diagnostic equipment (e.g., ventilator, cath lab) is unavailable. |
| `INSUFFICIENT_CLINICAL_CAPACITY` | Beds exist physically, but safe staffing/acuity ratio cannot be met. |
| `PATIENT_UNSTABLE_FOR_TRANSFER` | Receiving clinician judges transit risk exceeds transfer benefit without stabilization. |
| `INCOMPLETE_CLINICAL_DATA` | Mandatory vitals, NEWS2, or SBAR information is missing or inconsistent. |
| `OUTSIDE_CATCHMENT_OR_POLICY` | Transfer falls outside regional referral agreement or hospital mandate. |

---

## 4. Clinical Question (`CLINICAL_QUESTION`)

Sent by a receiving hospital when additional clinical information is needed before issuing an `OFFER` or `REFUSAL`.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `question_id` | `string` | Yes | Format: `CQ-XXXX` | Unique identifier for the clinical question. |
| `asking_hospital_id` | `string` | Yes | Valid `hospital_id` | Hospital requesting clarification. |
| `asking_clinician` | `string` | Yes | Non-empty string | Name or role of the reviewing clinician. |
| `question_category` | `string` (enum) | Yes | `"VITALS_CLARIFICATION"`, `"DIAGNOSTICS_LABS"`, `"AIRWAY_HEMODYNAMICS"`, `"MEDICATION_HISTORY"`, `"INFECTION_CONTROL"`, `"OTHER"` | Category of the clinical inquiry for structured triage. |
| `question_text` | `string` | Yes | Non-empty, max 1000 chars | Specific clinical question(s) posed to the referring team. |
| `requested_fields` | `array[string]` | No | e.g., `["lactate_mmol_l", "ecg_findings", "intubation_status"]` | Optional structured list of clinical attributes requested. |
| `is_blocking_decision` | `boolean` | Yes | `true` \| `false` | Whether an answer is mandatory before an `OFFER` can be made. |
| `answer_due_by` | `string` (ISO 8601) | Yes | Must be `> timestamp` | Deadline for the referring team to reply with an `ANSWER`. |

---

## 5. Answer (`ANSWER`)

Sent by the referring hospital or coordination agent in direct response to a `CLINICAL_QUESTION`.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `question_id` | `string` | Yes | Must match the target `CLINICAL_QUESTION.question_id` | Reference to the clinical question being answered. |
| `answering_clinician` | `string` | Yes | Non-empty string | Name or role of the referring clinician or agent providing the answer. |
| `answer_text` | `string` | Yes | Non-empty, max 1500 chars | Direct clinical response addressing the question. |
| `structured_data` | `object` \| `null` | No | Key-value map matching `requested_fields` | Optional structured clinical values (e.g., lab results, imaging summary). |
| `updated_vitals` | `object` \| `null` | No | Same schema as `TRANSFER_REQUEST.vitals` | Updated vital signs if reassessed since the initial request. |
| `updated_news2_assessment` | `object` \| `null` | Conditional | Required if `updated_vitals` is provided | Recomputed `calculate_NEWS2` result matching `updated_vitals`. |
| `attachments` | `array[string]` | No | List of URI/document IDs | Optional references to ECG, lab PDFs, or imaging studies. |

---

## 6. Reservation (`RESERVATION`)

Sent to place a **time-bounded hold** on a specific bed/slot at the selected hospital, preventing double-booking while transport is arranged.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `reservation_id` | `string` | Yes | Format: `RES-XXXX` | Unique identifier for the bed reservation hold. |
| `offer_id` | `string` | Yes | Must reference an active `OFFER.offer_id` | Offer on which this reservation is based. |
| `hospital_id` | `string` | Yes | Valid `hospital_id` | Hospital holding the reserved bed. |
| `department` | `string` | Yes | e.g., `"ICU"`, `"Emergency"`, `"Cardiology"` | Department where the bed is held. |
| `reserved_bed_label` | `string` \| `null` | No | e.g., `"ICU-BED-04"` | Optional physical bed or bay identifier assigned by the hospital. |
| `hold_status` | `string` (enum) | Yes | `"ACTIVE"`, `"EXPIRED"`, `"CONFIRMED"`, `"RELEASED"` | Lifecycle state of the reservation hold. |
| `reserved_at` | `string` (ISO 8601) | Yes | UTC timestamp | Timestamp when the bed hold started. |
| `ttl_minutes` | `integer` | Yes | `> 0` (e.g., `30`, `60`) | Time-to-live duration of the hold in minutes. |
| `expires_at` | `string` (ISO 8601) | Yes | Must equal `reserved_at + ttl_minutes` (`> reserved_at`) | Strict expiry timestamp after which the hold auto-releases if not confirmed. |

---

## 7. Confirmation (`CONFIRMATION`)

Sent once the reservation is locked in and patient dispatch is finalized, committing both hospitals to the transfer.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `confirmation_id` | `string` | Yes | Format: `CONF-XXXX` | Unique identifier for the confirmed transfer booking. |
| `reservation_id` | `string` | Yes | Must reference an `"ACTIVE"` `RESERVATION.reservation_id` | Bed reservation being converted to a confirmed admission. |
| `hospital_id` | `string` | Yes | Valid `hospital_id` | Receiving hospital confirming or receiving confirmation. |
| `department` | `string` | Yes | e.g., `"ICU"` | Confirmed receiving department. |
| `reserved_bed_label` | `string` \| `null` | No | e.g., `"ICU-BED-04"` | Confirmed bed/bay assignment. |
| `confirmed_by` | `string` | Yes | Non-empty string | Identifier of the authorizing clinician or coordination agent. |
| `dispatch_time` | `string` (ISO 8601) | Yes | UTC timestamp | Actual or scheduled ambulance departure time from origin hospital. |
| `estimated_arrival_time` | `string` (ISO 8601) | Yes | Must be `>= dispatch_time` | Expected arrival time (`dispatch_time + transfer_time_minutes`). |
| `transport_unit_id` | `string` \| `null` | No | e.g., `"SAMU-12"` | Ambulance or medical transport unit callsign. |
| `handoff_contact` | `string` | Yes | Non-empty string | Direct contact/extension for the receiving handoff team. |

---

## 8. Cancellation (`CANCELLATION`)

Sent by either party (or triggered on reservation expiry) to abort a pending request, offer, reservation, or confirmed transfer and release any held resources.

| Field | Type | Required | Constraints / Allowed Values | Description |
| :--- | :--- | :--- | :--- | :--- |
| `cancellation_id` | `string` | Yes | Format: `CANC-XXXX` | Unique identifier for the cancellation event. |
| `target_type` | `string` (enum) | Yes | `"TRANSFER_REQUEST"`, `"OFFER"`, `"RESERVATION"`, `"CONFIRMATION"` | Type of protocol entity being cancelled. |
| `target_id` | `string` | Yes | ID of the target (`transfer_id`, `offer_id`, `reservation_id`, or `confirmation_id`) | Identifier of the specific record being cancelled. |
| `cancelled_by` | `string` | Yes | e.g., `"AGENT-TAHWIL"`, `"H-01"`, `"H-02"` | Actor initiating the cancellation. |
| `cancellation_reason_code` | `string` (enum) | Yes | `"PATIENT_STABILIZED"`, `"PATIENT_DECEASED"`, `"ALTERNATIVE_HOSPITAL_SELECTED"`, `"RESERVATION_EXPIRED"`, `"HOSPITAL_CAPACITY_LOST"`, `"TRANSPORT_UNAVAILABLE"`, `"REQUEST_WITHDRAWN"` | Standardized reason code for cancellation. |
| `cancellation_notes` | `string` \| `null` | No | Max 500 chars | Optional free-text details explaining the cancellation. |
| `release_reserved_bed` | `boolean` | Yes | `true` \| `false` | Whether an associated bed hold must be immediately returned to `available_beds`. |
| `effective_at` | `string` (ISO 8601) | Yes | UTC timestamp | Timestamp when the cancellation takes effect. |

---

## 9. Transfer States and Allowed Transitions

Each patient transfer (`transfer_id`) follows a strict finite state machine managed by `AGENT-TAHWIL`.

### 9.1 State Definitions

| State | Category | Description | Held Resources |
| :--- | :--- | :--- | :--- |
| `DRAFT` | Initial | Patient record (`vitals`, `sbar_context`) assembled and `calculate_NEWS2` computed; awaiting Referring Clinician Sign-Off #1. | None |
| `REQUESTED` | Waiting | `TRANSFER_REQUEST` dispatched to selected hospital; waiting for `OFFER`, `REFUSAL`, or `CLINICAL_QUESTION`. | None |
| `CLARIFICATION_PENDING` | Waiting | `CLINICAL_QUESTION` received from target hospital; waiting for referring team's `ANSWER`. | None |
| `OFFER_RECEIVED` | Waiting | `OFFER` received from target hospital; waiting for `AGENT-TAHWIL` / origin team to lock the bed via `RESERVATION`. | Soft offer (`offer_valid_until`, not yet locked) |
| `RESERVED` | Waiting | `RESERVATION` active; bed atomically decremented and held until `expires_at` while transport dispatch is finalized. | 1 bed locked (`available_beds -= 1`) |
| `REROUTING` | Transient | Previous target hospital refused or timed out; `select_best_hospital` is queried excluding failed/exhausted hospitals. | None |
| `CONFIRMED` | Active / Final | `CONFIRMATION` sent after both human sign-offs; patient dispatched and receiving team committed. | 1 bed committed |
| `CANCELLED` | Terminal | Transfer aborted via `CANCELLATION` (manual withdrawal, clinical change, or post-confirmation abort); any held bed is released. | None |
| `EXPIRED` | Terminal | Transfer terminated after a waiting-state timeout when no retry budget or alternative hospital remains; escalated to human coordinator. | None |

### 9.2 Allowed State Transitions

| From State | Event / Trigger | Guard / Condition | To State | Side Effects |
| :--- | :--- | :--- | :--- | :--- |
| `DRAFT` | Dispatch transfer | Referring Clinician Sign-Off #1 recorded & `select_best_hospital` returns candidate | `REQUESTED` | Emit `TRANSFER_REQUEST`; start `response_deadline` timer. |
| `DRAFT` | Abort before send | Manual cancellation before dispatch | `CANCELLED` | Emit `CANCELLATION` (`REQUEST_WITHDRAWN`). |
| `REQUESTED` | Receive `CLINICAL_QUESTION` | `timestamp <= response_deadline` | `CLARIFICATION_PENDING` | Pause/switch to `answer_due_by` timer. |
| `REQUESTED` | Receive `OFFER` | Receiving Clinician Sign-Off #2 present & `timestamp <= response_deadline` | `OFFER_RECEIVED` | Start `offer_valid_until` timer. |
| `REQUESTED` | Receive `REFUSAL` | Valid `refusal_reason_code` from fixed list | `REROUTING` | Mark hospital as refused for this `transfer_id`. |
| `REQUESTED` | `response_deadline` reached | No `OFFER`/`REFUSAL`/`CLINICAL_QUESTION` received | `REROUTING` | Emit `CANCELLATION` (`REQUEST_WITHDRAWN` or timeout log); mark hospital unresponsive. |
| `REQUESTED` | Send `CANCELLATION` | Origin withdraws request | `CANCELLED` | Emit `CANCELLATION` (`release_reserved_bed = false`). |
| `CLARIFICATION_PENDING` | Send `ANSWER` | `timestamp <= answer_due_by` | `REQUESTED` | Resume awaiting `OFFER` or `REFUSAL`; update `vitals`/`NEWS2` if changed. |
| `CLARIFICATION_PENDING` | `answer_due_by` reached | `is_blocking_decision == true` and no `ANSWER` sent | `REROUTING` | Emit `CANCELLATION`; exclude/re-evaluate target hospital. |
| `CLARIFICATION_PENDING` | Send `CANCELLATION` | Patient status changed / withdrawn | `CANCELLED` | Emit `CANCELLATION`. |
| `OFFER_RECEIVED` | Send `RESERVATION` | `timestamp <= offer_valid_until` & atomic bed lock succeeds (`available_beds >= 1`) | `RESERVED` | Decrement `available_beds` by 1; start `expires_at` timer. |
| `OFFER_RECEIVED` | Bed lock fails (last bed taken) | `available_beds == 0` at reservation commit | `REROUTING` | Receive `REFUSAL` (`NO_AVAILABLE_BEDS`); re-query `select_best_hospital`. |
| `OFFER_RECEIVED` | `offer_valid_until` reached | Offer expired before reservation | `REROUTING` | Emit `CANCELLATION` on `OFFER`. |
| `OFFER_RECEIVED` | Send `CANCELLATION` | Origin declines offer | `CANCELLED` | Emit `CANCELLATION` (`ALTERNATIVE_HOSPITAL_SELECTED` or `REQUEST_WITHDRAWN`). |
| `RESERVED` | Send `CONFIRMATION` | `timestamp <= expires_at` & Sign-Off #1 + Sign-Off #2 verified | `CONFIRMED` | Set `hold_status = "CONFIRMED"`; cancel expiry timer; dispatch transport. |
| `RESERVED` | `expires_at` reached | No `CONFIRMATION` received before `expires_at` | `REROUTING` | Set `hold_status = "EXPIRED"`; emit `CANCELLATION` (`RESERVATION_EXPIRED`, `release_reserved_bed = true`); increment `available_beds` by 1. |
| `RESERVED` | Send `CANCELLATION` | Either party aborts (`PATIENT_STABILIZED`, `HOSPITAL_CAPACITY_LOST`, etc.) | `CANCELLED` | Set `hold_status = "RELEASED"`; emit `CANCELLATION` (`release_reserved_bed = true`); increment `available_beds` by 1. |
| `REROUTING` | Candidate found | Alternative hospital available & `reroute_count < max_reroutes` (default `3`) | `REQUESTED` | Increment `reroute_count`; emit new `TRANSFER_REQUEST`. |
| `REROUTING` | No candidate / budget exhausted | `select_best_hospital` returns `"There is no"` OR `reroute_count >= max_reroutes` | `EXPIRED` | Escalate immediately to human regional dispatch coordinator. |
| `CONFIRMED` | Emergency `CANCELLATION` | Pre-arrival abort (`PATIENT_DECEASED`, `TRANSPORT_UNAVAILABLE`, `HOSPITAL_CAPACITY_LOST`) | `CANCELLED` | Emit `CANCELLATION` (`release_reserved_bed = true`); increment `available_beds` by 1. |

### 9.3 State Machine Diagram

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> REQUESTED : Sign-Off #1 + TRANSFER_REQUEST
    DRAFT --> CANCELLED : Withdraw

    REQUESTED --> CLARIFICATION_PENDING : CLINICAL_QUESTION
    CLARIFICATION_PENDING --> REQUESTED : ANSWER

    REQUESTED --> OFFER_RECEIVED : OFFER (Sign-Off #2)
    REQUESTED --> REROUTING : REFUSAL / Timeout
    CLARIFICATION_PENDING --> REROUTING : Answer Timeout

    OFFER_RECEIVED --> RESERVED : RESERVATION (atomic lock)
    OFFER_RECEIVED --> REROUTING : Lock Failed / Offer Timeout

    RESERVED --> CONFIRMED : CONFIRMATION (Both Sign-Offs)
    RESERVED --> REROUTING : RESERVATION Timeout (Bed Released)

    REROUTING --> REQUESTED : Next Hospital Selected
    REROUTING --> EXPIRED : No Beds / Max Reroutes

    REQUESTED --> CANCELLED : CANCELLATION
    CLARIFICATION_PENDING --> CANCELLED : CANCELLATION
    OFFER_RECEIVED --> CANCELLED : CANCELLATION
    RESERVED --> CANCELLED : CANCELLATION (Bed Released)
    CONFIRMED --> CANCELLED : Emergency Abort (Bed Released)

    CONFIRMED --> [*]
    CANCELLED --> [*]
    EXPIRED --> [*]
```

---

## 10. Waiting-State Timeouts

Every waiting state has a strict upper bound anchored to an explicit ISO 8601 message field so no transfer can hang indefinitely.

| Waiting State | Anchor Field | `IMMEDIATE` Timeout | `URGENT` Timeout | `ROUTINE` Timeout | On Timeout Action |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `REQUESTED` | `TRANSFER_REQUEST.response_deadline` | **5 minutes** | **10 minutes** | **20 minutes** | Target hospital marked unresponsive; transfer transitions to `REROUTING` (`reroute_count += 1`). |
| `CLARIFICATION_PENDING` | `CLINICAL_QUESTION.answer_due_by` | **5 minutes** | **10 minutes** | **15 minutes** | If `is_blocking_decision == true`, cancel pending request and transition to `REROUTING`; if `false`, proceed with available data. |
| `OFFER_RECEIVED` | `OFFER.offer_valid_until` | **5 minutes** | **10 minutes** | **15 minutes** | Unreserved offer lapses automatically; transition to `REROUTING` (or `CANCELLED` if another offer was chosen). |
| `RESERVED` | `RESERVATION.expires_at` (`reserved_at + ttl_minutes`) | **15 minutes** | **30 minutes** | **45 minutes** | Set `hold_status = "EXPIRED"`, emit `CANCELLATION` (`cancellation_reason_code = "RESERVATION_EXPIRED"`, `release_reserved_bed = true`), restore `available_beds += 1`, and transition to `REROUTING` (or `EXPIRED` if retries exhausted). |

> [!NOTE]
> Default `max_reroutes` is **3** (or exhaustion of all eligible hospitals in `HOSPITALS_DATABASE`). Once exhausted, the workflow enters `EXPIRED` and alerts the human regional coordinator for manual override.

---

## 11. Contention Rule: Two Patients Competing for the Last Bed

When `available_beds == 1` in a `(hospital_id, department)` and two concurrent workflows (`T1` and `T2`) target that last bed, the protocol enforces a **deterministic, non-preemptive atomic reservation rule**:

1. **Atomic Lock at `RESERVATION` (Never at `OFFER`)**:
   - Issuing an `OFFER` does **not** decrement `available_beds`; multiple active offers may temporarily reference the last available bed.
   - Bed allocation executes inside an atomic compare-and-swap / row-level lock on `(hospital_id, department)` only when processing `RESERVATION`:
     ```text
     IF available_beds >= 1:
         available_beds -= 1
         create RESERVATION (hold_status = "ACTIVE")
     ELSE:
         reject with REFUSAL (refusal_reason_code = "NO_AVAILABLE_BEDS")
     ```
2. **Simultaneous Queue Arbitration Order (Before Any `RESERVATION` Is Committed)**:
   - If two `TRANSFER_REQUEST` / `RESERVATION` attempts enter the hospital's allocation queue within the same arbitration tick, the single remaining bed is awarded strictly in this order:
     1. **Higher `urgency_priority`**: `IMMEDIATE` > `URGENT` > `ROUTINE`.
     2. **Critical Single-Parameter Flag**: `news2_assessment.single_parameter_3_alert == true` beats `false`.
     3. **Higher Clinical Severity**: Higher `news2_assessment.total_score` (integer comparison).
     4. **FIFO Timestamp**: Earlier `TRANSFER_REQUEST.timestamp` (UTC).
     5. **Deterministic Tie-Breaker**: Lexicographically smaller `transfer_id`.
3. **Non-Preemption Once Reserved**:
   - Once `RESERVATION` transitions to `hold_status = "ACTIVE"` (or `CONFIRMED`), a later-arriving patient—even with a higher NEWS2 score—**cannot** silently evict the held bed.
   - Preemption requires an explicit human clinician override emitting a `CANCELLATION` (`HOSPITAL_CAPACITY_LOST`) for the displaced patient.
4. **Outcome for the Losing Patient**:
   - Immediately receives `REFUSAL` with `refusal_reason_code = "NO_AVAILABLE_BEDS"` and transitions to `REROUTING` to select the next available facility.

---

## 12. The Two Mandatory Human Sign-Offs

While `AGENT-TAHWIL` automates `calculate_NEWS2`, `select_best_hospital`, message routing, and timeout tracking, **two independent human clinician sign-offs** are mandatory safety gates. A transfer cannot reach `CONFIRMED` without both recorded in the audit trail.

| Gate | Sign-Off Role | Transition Gated | Verified Items | Protocol Enforcement |
| :--- | :--- | :--- | :--- | :--- |
| **Sign-Off #1 (Origin)** | **Referring Clinician** (Attending Physician at `origin_hospital_id`) | `DRAFT -> REQUESTED` (and re-verified prior to `RESERVED -> CONFIRMED` if vitals changed) | 1. Raw `vitals` and `calculate_NEWS2` score accuracy.<br>2. `sbar_context` clinical summary completeness.<br>3. `required_specialty` and `transport_mode_needed`.<br>4. Patient stability for transit. | `TRANSFER_REQUEST` cannot be dispatched until Sign-Off #1 is logged; any `ANSWER` with `updated_vitals` that raises `risk_level` requires re-confirmation by Sign-Off #1. |
| **Sign-Off #2 (Destination)** | **Receiving Clinician** (On-call Specialist at receiving `hospital_id`) | `REQUESTED / CLARIFICATION_PENDING -> OFFER_RECEIVED` and `RESERVED -> CONFIRMED` | 1. Clinical acceptance for the target `department`.<br>2. Bed, staffing, and equipment readiness (`offer_conditions`).<br>3. Named receiving contact (`handoff_contact`) and bed assignment (`reserved_bed_label`). | Every `OFFER` requires a non-empty `receiving_clinician`; `CONFIRMATION` requires `confirmed_by` and `handoff_contact` linked to Sign-Off #2. |

---

## 13. Sequence Diagrams

### 13.1 Normal Case (Request → Offer → Reservation → Confirmation)

```mermaid
sequenceDiagram
    autonumber
    participant Doc1 as Referring Clinician (Origin)
    participant Agent as AGENT-TAHWIL (Coordinator)
    participant Hosp2 as Receiving Hospital (H-02)
    participant Doc2 as Receiving Clinician (H-02)

    Doc1->>Agent: Human Sign-Off #1 (Verify vitals, NEWS2, SBAR, transport)
    Agent->>Hosp2: TRANSFER_REQUEST (patient_id, vitals, news2_assessment, sbar_context, required_specialty)
    Hosp2->>Doc2: Present clinical summary for review
    Doc2->>Hosp2: Human Sign-Off #2 (Approve ICU admission)
    Hosp2->>Agent: OFFER (offer_id, available_beds, receiving_clinician, offer_valid_until)
    Agent->>Hosp2: RESERVATION (reservation_id, offer_id, ttl_minutes=15, expires_at)
    Note over Hosp2: Atomic lock: available_beds -= 1<br/>hold_status = ACTIVE
    Agent->>Hosp2: CONFIRMATION (confirmation_id, reservation_id, confirmed_by, dispatch_time, ETA, handoff_contact)
    Note over Agent,Hosp2: State = CONFIRMED (Both Sign-Offs logged)
```

### 13.2 Refusal Then Re-Route (`H-01` Refuses → Re-Route to `H-02`)

```mermaid
sequenceDiagram
    autonumber
    participant Doc1 as Referring Clinician (Origin)
    participant Agent as AGENT-TAHWIL (Coordinator)
    participant Hosp1 as Hospital H-01 (EPH Tébessa)
    participant Hosp2 as Hospital H-02 (CHU Annaba)
    participant Doc2 as Receiving Clinician (H-02)

    Doc1->>Agent: Human Sign-Off #1
    Agent->>Hosp1: TRANSFER_REQUEST (required_specialty="ICU", response_deadline)
    Hosp1-->>Agent: REFUSAL (refusal_reason_code="NO_AVAILABLE_BEDS", department="ICU")
    Note over Agent: State: REQUESTED -> REROUTING<br/>Exclude H-01, run select_best_hospital
    Agent->>Hosp2: TRANSFER_REQUEST (transfer_id, required_specialty="ICU", response_deadline)
    Hosp2->>Doc2: Review case
    Doc2->>Hosp2: Human Sign-Off #2
    Hosp2->>Agent: OFFER (offer_id, available_beds=5, offer_valid_until)
    Agent->>Hosp2: RESERVATION (reservation_id, offer_id, ttl_minutes=15, expires_at)
    Note over Hosp2: Atomic lock: available_beds 5 -> 4
    Agent->>Hosp2: CONFIRMATION (confirmation_id, reservation_id, dispatch_time, ETA)
    Note over Agent,Hosp2: State = CONFIRMED at H-02
```

### 13.3 Timeout (Reservation Expires → Auto-Release → Re-Route)

```mermaid
sequenceDiagram
    autonumber
    participant Doc1 as Referring Clinician (Origin)
    participant Agent as AGENT-TAHWIL (Coordinator)
    participant Hosp1 as Receiving Hospital (H-01)
    participant Hosp2 as Alternative Hospital (H-02)

    Doc1->>Agent: Human Sign-Off #1
    Agent->>Hosp1: TRANSFER_REQUEST (urgency_priority="IMMEDIATE")
    Hosp1->>Agent: OFFER (offer_id="OFF-101", available_beds=2, offer_valid_until)
    Agent->>Hosp1: RESERVATION (reservation_id="RES-201", ttl_minutes=15, expires_at)
    Note over Hosp1: Atomic lock: available_beds 2 -> 1<br/>State = RESERVED
    Note over Agent,Hosp1: Ambulance dispatch delayed; current time > expires_at
    Agent->>Hosp1: CANCELLATION (target_type="RESERVATION", target_id="RES-201", cancellation_reason_code="RESERVATION_EXPIRED", release_reserved_bed=true)
    Note over Hosp1: hold_status = EXPIRED<br/>Bed released: available_beds 1 -> 2
    Note over Agent: State: RESERVED -> REROUTING (reroute_count += 1)
    alt Alternative hospital available (reroute_count < max_reroutes)
        Agent->>Hosp2: TRANSFER_REQUEST (new target hospital)
    else No beds or max_reroutes reached
        Note over Agent,Doc1: State = EXPIRED -> Escalate to Human Coordinator
    end
```
