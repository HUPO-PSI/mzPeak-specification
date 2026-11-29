import re
from itertools import chain
from pathlib import Path

MUST_PATTERN = re.compile(r"\*+MUST\*+")
MUST_NOT_PATTERN = re.compile(r"\*+MUST NOT\*+|(?:\*+MUST\*+ not)")
SHOULD_PATTERN = re.compile(r"\*+SHOULD\*+")
SHOULD_NOT_PATTERN = re.compile(r"\*+SHOULD NOT\*+|(?:\*+SHOULD\*+ not)")
MAY_PATTERN = re.compile(r"\*+MAY\*+")
NOT_PATTERN = re.compile(r"\*+NOT\*+")

class_to_content = {
    "must-chip": ["MUST", "MUST NOT", "SHALL", "REQUIRED", "SHALL NOT"],
    "should-chip": ["SHOULD", "SHOULD NOT", "RECOMMENDED"],
    "may-chip": ["MAY", "OPTIONAL"],
    "not-chip": ["NOT"],
}

def compile_patterns(tag_map: dict[str, list[str]]) -> list[tuple[re.Pattern, str]]:
    out = []
    for cls_name, tags in tag_map.items():
        for t in tags:
            pat = re.compile(fr'\*+{t}\*+')
            out_tag = f"[{t}]{{class={cls_name}}}"
            out.append((pat, out_tag))
    return out

patterns = compile_patterns(class_to_content)

for root, _, files in chain(Path("./docs/").walk(), Path("schema/meta").walk()):
    for f in files:
        if f.endswith('.md'):
            source = text = (root / f).read_text()
            tick = 0
            for pat, tag in patterns:
                tmp = pat.sub(tag, text)
                if tmp != text:
                    tick += 1
                text = tmp
            if source != text:
                print("Updating", root / f)
                (root / f).write_text(text)
