"""
Guide data structure.

This is the same shape you defined in the notebook — one Guide per
troubleshooting entry in either knowledge base document. `collection`
is the one field added here (not in the notebook) so the engine can
tell a Common guide from a Complex guide once both are loaded together.
"""

from dataclasses import dataclass, field, asdict


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    guide_id: str
    section: str
    text: str
    category: str = ""
    team: str = ""
    collection: str = ""
    order: int = 0

    def embed_text(self) -> str:
        return f"{self.guide_id} — {self.section}: {self.text}"


@dataclass
class Guide:
    guide_id: str
    title: str
    collection: str = ""       # "common" | "complex"
    category: str = ""
    identifier: str = ""
    problem: str = ""
    visual: list = field(default_factory=list)
    symptoms: list = field(default_factory=list)
    causes: list = field(default_factory=list)
    steps: list = field(default_factory=list)
    decision: str = ""
    solution: str = ""
    escalation: str = ""
    team: str = ""
    related: list = field(default_factory=list)

    def search_text(self) -> str:
        """All the text used to match this guide against a customer problem."""
        # Identifiers and titles are the strongest retrieval signals, so give
        # them more weight than the long explanatory sections.
        return " ".join([
            self.identifier, self.identifier,
            self.title, self.title, self.title,
            self.problem,
            " ".join(self.symptoms),
            " ".join(self.causes),
            " ".join(self.visual),
        ])

    def to_dict(self) -> dict:
        return asdict(self)

    def to_chunks(self) -> list[Chunk]:
        chunks: list[Chunk] = []

        def add(section: str, text: str, order: int) -> None:
            clean = (text or "").strip()
            if clean:
                chunks.append(Chunk(
                    chunk_id=f"{self.guide_id}#{section}-{order}",
                    guide_id=self.guide_id,
                    section=section,
                    text=clean,
                    category=self.category,
                    team=self.team,
                    collection=self.collection,
                    order=order,
                ))

        add("problem", self.problem, 1)
        for index, text in enumerate(self.visual, start=1):
            add("visual", text, index)
        for index, text in enumerate(self.symptoms, start=1):
            add("symptom", text, index)
        for index, text in enumerate(self.causes, start=1):
            add("cause", text, index)
        for index, text in enumerate(self.steps, start=1):
            add("step", text, index)
        add("decision", self.decision, 1)
        add("solution", self.solution, 1)
        add("escalation", self.escalation, 1)
        return chunks

    @staticmethod
    def from_dict(data: dict) -> "Guide":
        return Guide(**data)
