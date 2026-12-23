"""What can be seen in the shape of a dissertation without judging its ideas: paragraphs, sentences, connectives, the proposal."""
import re
from collections import Counter

from pydantic import BaseModel, ConfigDict

CONNECTIVES = ("além disso", "ademais", "outrossim", "portanto", "logo", "assim", "dessa forma", "desse modo", "dessa maneira", "diante disso",
               "no entanto", "entretanto", "contudo", "todavia", "porém", "mas", "embora", "ainda que", "apesar", "porque", "pois", "já que", "uma vez que",
               "visto que", "por exemplo", "como", "ou seja", "isto é", "nesse sentido", "nesse contexto", "por conseguinte", "consequentemente",
               "em primeiro lugar", "por fim", "em suma", "enquanto", "por outro lado", "assim como", "bem como", "para que", "a fim de")

# The proposal answers: who acts, what they do, by what means, to what effect. The fifth element, detail, is left as a question.
PROPOSAL = {
    "agent": r"\b(governo|estado|ministério\w*|mec|prefeitura\w*|escolas?|mídia|família\w*|sociedade|congresso|poder (?:público|executivo|legislativo|judiciário)|ongs?|empresas?|instituiç\w+|secretaria\w*)\b",
    "action": r"\b(dev\w+|cabe|é (?:necessári[oa]|preciso|fundamental|imprescindível|dever)|precis\w+|necessita\w*)\b",
    "means": r"\b(por meio d\w+|através d\w+|mediante|por intermédio|com a (?:criação|realização|implementação|ajuda)|a partir d\w+|via)\b",
    "effect": r"\b(a fim d\w+|afim d\w+|para que|com o (?:objetivo|intuito|propósito|fim)|com a finalidade|visando|de (?:modo|forma|maneira) (?:a|que)|assim,? \w+rá)\b",
}
_SENTENCE = re.compile(r"[^.!?\n]+[.!?]*")
_WORD = re.compile(r"\w+(?:-\w+)*")


class Structure(BaseModel):
    model_config = ConfigDict(extra="forbid")
    words: int
    paragraphs: int
    sentences: int
    longest_sentence_words: int
    longest_sentence: tuple[int, int]            # character positions
    connectives: dict[str, int]
    proposal: dict[str, bool]                    # looked for in the last two paragraphs

    @property
    def proposal_elements(self) -> int:
        return sum(self.proposal.values())


def describe(text: str) -> Structure:
    paragraphs = [p for p in text.split("\n") if p.strip()]
    if not paragraphs:
        raise ValueError("empty text")
    sentences = [(m.start(), m.end(), len(_WORD.findall(m.group(0)))) for m in _SENTENCE.finditer(text)]
    sentences = [s for s in sentences if s[2]]
    longest = max(sentences, key=lambda s: s[2])
    low = text.casefold()
    used = Counter({c: len(re.findall(rf"\b{re.escape(c)}\b", low)) for c in CONNECTIVES})
    ending = "\n".join(paragraphs[-2:]).casefold()
    return Structure(words=len(_WORD.findall(text)), paragraphs=len(paragraphs), sentences=len(sentences), longest_sentence_words=longest[2],
                     longest_sentence=(longest[0], longest[1]), connectives={c: n for c, n in used.items() if n},
                     proposal={k: bool(re.search(p, ending)) for k, p in PROPOSAL.items()})
