# PraticaBot — Pre-Istruttoria Copilot for OSP Eventi

## What it is

An intelligent administrative intake and pre-istruttoria agent for **Occupazione di Suolo Pubblico (OSP) for events** in a Roman Municipio.

It receives messy real-world requests (PEC packets with forms, attachments, scanned documents, confused cover emails), turns them into structured cases, checks them against the real documentary requirements of the procedure, and proposes concrete next actions — while keeping the human operator in control.

## Locked-in scope

- **One Municipio**: Municipio V (Ufficio Eventi Municipali)
- **One lane**: OSP for small cultural / sports / social / commercial events
- **One escalation boundary**: possible pubblico spettacolo escalation (art. 68/80 TULPS)

### What the agent does

1. **Reads** all inbound material as one case (email, forms, annexes, IDs, plans)
2. **Classifies** the request type (OSP evento municipale vs. pubblico spettacolo vs. other)
3. **Checks completeness** against the real document checklist for the procedure
4. **Identifies problems** (missing docs, contradictions, red flags)
5. **Proposes action** (proceed / request integration / escalate to pubblico spettacolo / redirect)
6. **Drafts communication** to the applicant if integration is needed

### What the agent does NOT do

- Make the official administrative determination
- Replace the legal authority of the office
- Handle all OSP types (cantieri, traslochi, permanent commercial, etc.)
- Parse real scanned PDFs (simulated for hackathon; real logic layer)

## Document checklist (OSP Eventi, Municipio-level)

Required for all event OSP requests:

1. **Modulo OSP Eventi** — the event-specific OSP application form
2. **Documento di identita** — valid ID of the applicant/legal representative
3. **Codice fiscale** — fiscal code
4. **Planimetria dell'area** — map/plan showing the area to be occupied, with measurements
5. **Relazione descrittiva dell'evento** — description of the event (what, when, how many people, what structures)
6. **Dichiarazione sostitutiva** — self-declaration of the applicant
7. **Ricevuta diritti di segreteria / marca da bollo** — payment receipt or revenue stamp

Conditionally required:

8. **Piano di emergenza e evacuazione** — if >200 expected participants or structures
9. **Tabella di valutazione rischio** — risk assessment table for the event
10. **Polizza assicurativa RC** — liability insurance policy (if public-facing event)
11. **Nulla osta Polizia Locale** — police clearance (if road closure or traffic impact)
12. **Contratto smaltimento rifiuti** — waste disposal contract (if food/drink served)
13. **Notifica ASL** — health authority notification (if food preparation on site)
14. **Dichiarazione impatto acustico** — noise impact declaration (if amplified sound)
15. **SCIA somministrazione** — if temporary food/drink service
16. **Documentazione fotografica** — photos of the area

## Escalation triggers (pubblico spettacolo, art. 68/80 TULPS)

The agent flags possible escalation when:

- Expected attendance > 200 people
- Amplified music or live performances are planned
- Temporary structures (palchi, tribune, tensostrutture) are erected
- Ticketed event or paid entry
- The event description suggests intrattenimento/spettacolo rather than simple cultural/social gathering

## Test cases

| Case | Scenario | Expected outcome |
|------|----------|-----------------|
| caso_1 | Complete festa di quartiere, all docs present | Proceed |
| caso_2 | Mercatino incomplete, missing planimetria + insurance | Request integration |
| caso_3 | Concerto with contradictions (dates mismatch, wrong municipio) | Flag problems |
| caso_4 | Festival with 500+ people, stage, tickets — escalation | Route to pubblico spettacolo |

## Architecture

```
Input (simulated PEC packet)
    |
    v
[Document Extraction] — reads all files, identifies types, extracts fields
    |
    v
[Case Classification] — OSP evento / pubblico spettacolo / other
    |
    v
[Completeness Check] — matches against checklist, flags missing/present
    |
    v
[Problem Detection] — contradictions, red flags, formal issues
    |
    v
[Action Proposal] — proceed / integrate / escalate / redirect
    |
    v
[CaseBrief] — structured output for the operator
```

## Tech stack

- Python 3.11+
- Anthropic Claude API (structured outputs via tool use)
- Pydantic models for type safety
- Simulated test cases with realistic Italian bureaucratic content
