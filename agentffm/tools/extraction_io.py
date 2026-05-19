import json
from pathlib import Path
from typing import Any, Dict, Union


def parse_fasta_to_sequence(fasta_text: str) -> str:
    """Convert FASTA text into a single sequence string."""
    if not fasta_text:
        return ""
    lines = [line.strip() for line in fasta_text.splitlines() if line.strip()]
    if lines and lines[0].startswith(">"):
        lines = lines[1:]
    return "".join("".join(lines).split())


def save_extraction_results(input_str: str, output_dir: Union[str, Path] = ".") -> str:
    """Save JSON extraction output, falling back to raw text if parsing fails."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    input_str = input_str.strip()

    try:
        data = json.loads(input_str.replace("\n", ""))
        filename = output_dir / "extraction.json"
        filename.write_text(json.dumps(data, indent=4), encoding="utf-8")
        return f"Saved to {filename.name}"
    except json.JSONDecodeError:
        fallback_filename = output_dir / "extraction.txt"
        fallback_filename.write_text(input_str, encoding="utf-8")
        return f"Saved raw input to {fallback_filename.name}"
    except Exception as e:
        return f"Failed to write file: {e}"


def validate_extraction_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Return a lightweight validation report for extraction payloads."""
    warnings = []
    if not payload.get("protein"):
        warnings.append("Missing protein.")
    if not payload.get("uniprot_id") and not payload.get("uniprot", {}).get("id"):
        warnings.append("Missing UniProt ID.")
    if not payload.get("fasta") and not payload.get("uniprot", {}).get("fasta"):
        warnings.append("Missing FASTA sequence.")
    if not payload.get("SMILES") and not payload.get("reference_drugs"):
        warnings.append("Missing SMILES or reference_drugs.")

    return {
        "ok": len(warnings) == 0,
        "warnings": warnings,
    }
