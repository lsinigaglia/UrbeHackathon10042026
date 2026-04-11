"""Pydantic models for the pre-istruttoria pipeline."""
from __future__ import annotations
from pydantic import BaseModel, Field


class ExtractedDocument(BaseModel):
    filename: str
    doc_type: str = Field(
        description="Tipo documento: modulo_osp, planimetria, documento_identita, "
        "email_pec, relazione_tecnica, polizza_assicurativa, ricevuta_pagamento, "
        "tabella_rischio, piano_emergenza, foto, privacy, altro"
    )
    summary: str = Field(description="Breve descrizione del contenuto")
    key_fields: dict = Field(default_factory=dict, description="Campi chiave estratti")
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class CaseClassification(BaseModel):
    case_type: str = Field(
        description="Tipo pratica: osp_evento_municipale, pubblico_spettacolo, "
        "osp_commerciale, osp_cantiere, non_classificabile"
    )
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    reasoning: str = Field(description="Motivazione della classificazione")
    escalation_flags: list[str] = Field(
        default_factory=list,
        description="Segnali che indicano possibile escalation a pubblico spettacolo"
    )


class ExtractionResult(BaseModel):
    documents: list[ExtractedDocument]
    classification: CaseClassification
    applicant_name: str = ""
    applicant_type: str = Field(default="persona_fisica", description="persona_fisica o ente/associazione")
    event_description: str = ""
    event_location: str = ""
    event_dates: str = ""
    expected_attendance: str = ""
    requested_area_sqm: str = ""


class ChecklistItem(BaseModel):
    document_name: str
    required: bool = True
    condition: str | None = None
    status: str = Field(description="presente, mancante, incerto")
    matched_file: str | None = None
    note: str = ""


class Problem(BaseModel):
    severity: str = Field(description="bloccante, da_verificare, nota")
    title: str
    description: str
    affected_fields: list[str] = Field(default_factory=list)


class ProposedAction(BaseModel):
    action: str = Field(
        description="procedi, richiedi_integrazione, rinvia_pubblico_spettacolo, "
        "reindirizza_ufficio, escalation_manuale"
    )
    explanation: str
    missing_items: list[str] = Field(default_factory=list)
    draft_communication: str = Field(
        default="",
        description="Bozza di comunicazione al cittadino (richiesta integrazione, etc.)"
    )


class CaseBrief(BaseModel):
    summary: str = Field(description="Riepilogo in 2-3 frasi")
    applicant_name: str = ""
    applicant_type: str = ""
    event_description: str = ""
    event_location: str = ""
    event_dates: str = ""
    expected_attendance: str = ""
    classification: CaseClassification
    completeness_score: float = Field(ge=0.0, le=1.0)
    checklist: list[ChecklistItem]
    problems: list[Problem]
    proposed_action: ProposedAction
    risk_score: int | None = Field(default=None, description="Punteggio tabella rischio se compilata")
    risk_level: str | None = Field(default=None, description="basso, medio, elevato")
    operator_notes: str = Field(description="Note operative per il funzionario")
