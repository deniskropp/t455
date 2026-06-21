import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

@dataclass
class KickLangSection:
    type: str
    name: str
    metadata: Dict[str, str] = field(default_factory=dict)
    content: str = ""
    sub_sections: List['KickLangSection'] = field(default_factory=list)

class KickLangParserV5:
    """
    KickLang v5.0 Parser - Supports Embodied-Code Era primitives:
    - ⫻bio/sync
    - ⫻humor/dna (via ⫻library)
    - Metadata [key=val]
    - Explicit nesting with ⫻end
    """

    def __init__(self):
        # Pattern for block start: ⫻type/name:subtype:place/index [meta=val]
        self.block_start_re = re.compile(r'^⫻(?P<type>[a-z/]+):(?P<name>[a-zA-Z0-9_/:-]+)(?:\s+(?P<meta>\[.*\]))?')
        # Pattern for metadata: [key=val]
        self.meta_re = re.compile(r'\[(?P<key>[a-zA-Z0-9_-]+)=(?P<val>[^\]]+)\]')
        # Pattern for block end: ⫻end/type:name
        self.block_end_re = re.compile(r'^⫻end/(?P<type>[a-z/]+):?(?P<name>[a-zA-Z0-9_/:-]*)')

    def parse_metadata(self, meta_str: Optional[str]) -> Dict[str, str]:
        if not meta_str:
            return {}
        return {m.group('key'): m.group('val') for m in self.meta_re.finditer(meta_str)}

    def parse(self, text: str) -> List[KickLangSection]:
        lines = text.splitlines()
        stack = []
        root_sections = []
        current_content = []

        for line in lines:
            stripped = line.strip()
            
            # Check for block end
            end_match = self.block_end_re.match(stripped)
            if end_match and stack:
                section = stack.pop()
                section.content = "\n".join(current_content).strip()
                current_content = []
                if stack:
                    stack[-1].sub_sections.append(section)
                else:
                    root_sections.append(section)
                continue

            # Check for block start
            start_match = self.block_start_re.match(stripped)
            if start_match:
                # If we were collecting content for a parent, save it? 
                # KickLang usually separates content into sections.
                if current_content and stack:
                    # Append as raw text or ignore? 
                    # For now, let's assume content belongs to the current open block.
                    pass
                
                new_section = KickLangSection(
                    type=start_match.group('type'),
                    name=start_match.group('name'),
                    metadata=self.parse_metadata(start_match.group('meta'))
                )
                stack.append(new_section)
                current_content = []
                continue

            # Otherwise, it's content
            current_content.append(line)

        # Handle any remaining blocks that weren't closed (though ⫻end is preferred)
        while stack:
            section = stack.pop()
            section.content = "\n".join(current_content).strip()
            current_content = []
            if stack:
                stack[-1].sub_sections.append(section)
            else:
                root_sections.append(section)

        return root_sections

    def validate(self, sections: List[KickLangSection]) -> List[str]:
        errors = []
        for section in sections:
            if section.type == "bio/sync":
                # Validate bio/sync fields
                required_fields = ["source", "target", "consent"]
                for field in required_fields:
                    if f"{field}:" not in section.content:
                        errors.append(f"Missing required field '{field}' in ⫻bio/sync:{section.name}")
            
            # Recurse
            errors.extend(self.validate(section.sub_sections))
        return errors

if __name__ == "__main__":
    # Quick self-test
    sample = """
⫻bio/sync:heartbeat [consent=explicit]
  source: CoherenceMonitorBridge.valence
  target: physical.heart_rate_variability
  trigger: barefoot_grounding_session
  consent: explicit
  map: digital_valence → somatic_coherence
⫻end/bio/sync:heartbeat
"""
    parser = KickLangParserV5()
    sections = parser.parse(sample)
    print(f"Parsed {len(sections)} sections")
    for s in sections:
        print(f"Type: {s.type}, Name: {s.name}, Meta: {s.metadata}")
        print(f"Content: {s.content}")
    
    errors = parser.validate(sections)
    if errors:
        print(f"Errors: {errors}")
    else:
        print("Validation successful")
