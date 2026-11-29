# TAHWIL Inter-Agent Transfer Protocol (`Cycle00`)

This document defines the structured message schemas for the **TAHWIL** medical referral and patient transfer coordination protocol in `Cycle00`. Field names and data structures align with [Input_Output_Schemas .py](../../Input_Output_Schemas%20.py), [functions.py](../functions.py), and [hospitals_db.py](../hospitals_db.py).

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

## Message Interaction Flow

```mermaid
sequenceDiagram
    participant S as Sending Agent / Origin Hospital
    participant R as Receiving Hospital Agent

    S->>R: TRANSFER_REQUEST (patient_id, vitals, NEWS2, SBAR, required_specialty)
    alt Clarification needed
        R->>S: CLINICAL_QUESTION (question_id, question_text, answer_due_by)
        S->>R: ANSWER (question_id, answer_text, updated_vitals?)
    end
    alt Cannot accept
        R->>S: REFUSAL (refusal_reason_code from fixed list)
    else Can accept
        R->>S: OFFER (offer_id, available_beds, offer_valid_until)
        S->>R: RESERVATION (reservation_id, offer_id, ttl_minutes, expires_at)
        alt Transfer proceeds before expires_at
            S->>R: CONFIRMATION (confirmation_id, reservation_id, dispatch_time, ETA)
        else Aborted or expired
            S->>R: CANCELLATION (target_id, cancellation_reason_code, release_reserved_bed=true)
        end
    end
```
