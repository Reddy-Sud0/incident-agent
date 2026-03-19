class EvidenceIndexer:
    """
    In-memory store of all evidence citations.
    Used by Verifier agent to validate claims.
    """
    def __init__(self):
        self.evidence = []

    def add(self, claim: str, source_path: str, int_line_start: int, int_line_end: int, evidence_text: str) -> str:
        """Returns formatted citation string: path:L{n}-L{m}"""
        base_path = source_path.split("/")[-1]
        
        if int_line_start == int_line_end:
            citation = f"{base_path}:L{int_line_start}"
        else:
            citation = f"{base_path}:L{int_line_start}-L{int_line_end}"
            
        self.evidence.append({
            "claim": claim,
            "source_path": source_path,
            "citation": citation,
            "line_start": int_line_start,
            "line_end": int_line_end,
            "evidence_text": evidence_text
        })
        return citation

    def verify_claim(self, claim: str) -> bool:
        """Returns True if claim has at least one citation."""
        for ev in self.evidence:
            if claim.lower() in ev["claim"].lower() or ev["claim"].lower() in claim.lower():
                return True
        return False

    def get_all(self) -> list[dict]:
        """Return full evidence index for report generation."""
        return self.evidence

    def get_uncited_claims(self, claims: list[str]) -> list[str]:
        """Return claims that have no evidence citation.
           Requires passing the full list of claims to check."""
        uncited = []
        for claim in claims:
            if not self.verify_claim(claim):
                uncited.append(claim)
        return uncited
