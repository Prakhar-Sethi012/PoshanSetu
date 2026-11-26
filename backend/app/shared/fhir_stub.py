from typing import Any, Protocol
from app.shared.fhir_dto import MaternalBirthRecordDTO


class FhirRchParserProtocol(Protocol):
    def parse_rch_bundle(self, bundle_json: dict[str, Any]) -> list[MaternalBirthRecordDTO]: ...


class StubFhirRchParser:
    """Unblocks Dev B RCH/U-WIN FHIR ingestion until Dev A finishes app/fhir/."""
    def parse_rch_bundle(self, bundle_json: dict[str, Any]) -> list[MaternalBirthRecordDTO]:
        if not bundle_json.get("entry"):
            return []
        return [
            MaternalBirthRecordDTO(
                source_ref="STUB-RCH-001",
                record_type="BIRTH",
                awc_id="AWC-GDC-001",
                birth_weight_kg=2.1,
                gestational_age_weeks=37,
                facility_id="PHC-GDC-01",
            )
        ]
