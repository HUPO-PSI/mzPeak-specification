#!/usr/bin/env python3
"""Translate a JSON Schema file to Markdown documentation."""
import argparse
import json
import re
from io import FileIO
from pathlib import Path
from urllib.request import urlopen


def resolve_ref(ref: str, root: dict) -> dict:
    if not ref.startswith("#"):
        return {"description": f"External reference: {ref}"}
    parts = ref.lstrip("#").lstrip("/").split("/")
    node = root
    for part in parts:
        if part:
            node = node.get(part, {})
    return node


def ref_name(ref: str) -> str:
    if ref.startswith("http"):
        token = ref.rsplit('/', 1)[-1].replace(".json", '')
        return f"{token.lower()}.md", token
    else:
        token = ref.rsplit("/", 1)[-1]
        return '#' + token, token


def type_str(schema: dict, root: dict) -> str:
    if "$ref" in schema:
        uri, name = ref_name(schema["$ref"])
        return f"[`{name}`]({uri})"
    t = schema.get("type")
    if t is None:
        for keyword in ("anyOf", "oneOf"):
            if keyword in schema:
                return " or ".join(type_str(s, root) for s in schema[keyword])
        if "enum" in schema:
            return "`enum`"
        return ""
    if isinstance(t, list):
        return " or ".join(f"`{x}`" for x in t)
    if t == "array":
        items = schema.get("items")
        return f"`array` of {type_str(items, root)}" if items else "`array`"
    return f"`{t}`"


def fmt_examples(examples: list) -> str:
    return ", ".join(f"`{json.dumps(e)}`" for e in examples)

def _mklink(mat):
    text = link = mat.group(1)
    if link.startswith("https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/"):
        text = link.replace(
            "https://raw.githubusercontent.com/HUPO-PSI/mzPeak-specification/refs/heads/main/schema/",
            ""
        )
    return f'[{text}]({link})'

def detect_link(text: str):
    return re.sub(r"(?<!\()(http(?:s)?://\S+)", _mklink, text)

def render_properties(schema: dict, root: dict, level: int) -> list[str]:
    properties = schema.get("properties", {})
    if not properties:
        return []
    required = schema.get("required", [])
    h = "#" * level
    lines = []

    lines += [f"{h} Properties", ""]
    lines += [
        "| Property | Type | Required | Description |",
        "|----------|------|:--------:|-------------|",
    ]
    for name, prop in properties.items():
        resolved = resolve_ref(prop["$ref"], root) if "$ref" in prop else prop
        req = "Yes" if name in required else "No"
        desc = detect_link(resolved.get("description", "&nbsp;").replace("\n", " "))
        lines.append(f"| `{name}` | {type_str(prop, root)} | {req} | {desc} |")
    lines.append("")

    outer_buffer = []
    outer_buffer += [f"{h} Property Details", ""]
    for name, prop in properties.items():
        resolved = resolve_ref(prop["$ref"], root) if "$ref" in prop else prop
        req_label = "*(required)*" if name in required else "*(optional)*"
        buffer = []
        buffer.append(f"**`{name}`** - {type_str(prop, root)} {req_label}")
        buffer.append("")
        detail_score = 0
        if desc := resolved.get("description", ""):
            buffer += [detect_link(desc), ""]
            detail_score += 1
        if desc := prop.get("x-key-space"):
            buffer += [
                f"*Key Space*: <span id=\"key-space-{desc.replace('_', '-')}\">{desc}</span>", ""
            ]
            detail_score += 2
        if desc := prop.get("x-references"):
            buffer += [
                f'*References Key*: {desc}',
                "",
            ]
            detail_score += 2
        if examples := resolved.get("examples", []):
            buffer += [f"*Examples:* {fmt_examples(examples)}", ""]
            detail_score += 2
        if enum := resolved.get("enum", []):
            vals = ", ".join(f"`{json.dumps(v)}`" for v in enum)
            buffer += [f"*Allowed values:* {vals}", ""]
            detail_score += 2
        if detail_score > 1:
            outer_buffer.extend(buffer)
    if len(outer_buffer) > 2:
        lines.extend(outer_buffer)
    return lines


def render_node(schema: dict, root: dict, level: int) -> list[str]:
    h = "#" * level
    lines = []
    if title := schema.get("title"):
        lines += [f"{h} {title}", ""]
    if desc := schema.get("description"):
        lines += [detect_link(desc), ""]
    t = schema.get("type")
    if t == "array" and "items" in schema:
        items = schema["items"]
        if "$ref" in items:
            uri, name = ref_name(items["$ref"])
            lines += [
                "**Type:** `array`",
                f"**Items:** [`{name}`]({uri})",
                "",
            ]
        else:
            lines += [f"**Type:** `array` of {type_str(items, root)}", ""]
    elif t:
        lines += [f"**Type:** `{t}`", ""]

    lines.extend(render_properties(schema, root, level + 1))

    for keyword, label in (("anyOf", "Any of"), ("oneOf", "One of"), ("allOf", "All of")):
        if keyword in schema:
            lines += [f"**{label}:**", ""]
            for sub in schema[keyword]:
                sub_t = type_str(sub, root)
                sub_d = sub.get("description", "")
                lines.append(f"- {sub_t}" + (f" — {detect_link(sub_d)}" if sub_d else ""))
            lines.append("")
    return lines


def render_definitions(defs: dict, root: dict) -> list[str]:
    lines = ["---", "", "## Definitions", ""]
    for name, schema in defs.items():
        lines.append("""<section class="json-def-section" markdown>""")
        lines += [f"### {name}", f'<a name="{name.lower()}"></a>', ""]
        lines.extend(render_node(schema, root, level=3))
        lines.append("</section>")
        lines += ["---", ""]
    return lines


def schema_to_markdown(schema: dict) -> str:
    root = schema

    lines = [
        """<section class="json-schema-section" markdown>""",
        f"# {schema.get('title', 'JSON Schema')}", ""]

    if desc := schema.get("description"):
        lines += [detect_link(desc), ""]

    if meta := schema.get("$meta"):  # noqa: SIM102
        if summary_uri := meta["summary"]:
            lines += [detect_link(urlopen(summary_uri).read().replace(b"\r", b"").decode('utf8')), ""]

    t = schema.get("type")
    lines.append("""<section class="json-type-section" markdown>""")
    if t == "array" and "items" in schema:
        items = schema["items"]
        if "$ref" in items:
            uri, name = ref_name(items["$ref"])
            lines += [
                "**Type:** `array`",
                f"**Items:** [`{name}`]({uri})",
                "",
            ]
        else:
            lines += [f"**Type:** `array` of {type_str(items, root)}", ""]
    elif t:
        lines += [f"**Type:** `{t}`", ""]

    lines.extend(render_properties(schema, root, level=2))
    lines.append("</section>")

    defs = schema.get("definitions") or schema.get("$defs")
    if defs:
        lines.extend(render_definitions(defs, root))
    lines.append("</section>")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Translate a JSON Schema file to Markdown documentation."
    )

    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="Output Markdown file (default: stdout)",
    )
    parser.add_argument(
        "schema", type=Path, help="Path to the JSON Schema file", nargs="+"
    )
    parser.add_argument('--force', action='store_true', help="Ignore the timestamp when overwriting")
    args = parser.parse_args()
    outfh = None
    if args.output:
        if Path(args.output).exists():
            out_stat = Path(args.output).stat()
            schema = Path(args.schema[0])
            schema_mtime = schema.stat().st_mtime
            schema = json.loads(args.schema[0].read_text(encoding="utf-8"))
            if summary := schema.get('$meta', {}).get('summary'):
                schema_mtime = max(Path(summary.split(":", 1)[1]).stat().st_mtime, schema_mtime)
            if schema_mtime <= out_stat.st_mtime and not args.force:
                print(
                    f"Schema last modified at time {schema_mtime}, rendered at time {out_stat.st_mtime}, skipping"
                )
                return 0
        outfh: FileIO = args.output.open("wt")
    for schema_path in args.schema:
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        md = schema_to_markdown(schema)
        if outfh:
            outfh.write(md)
            print(f"Written to {args.output}")
        else:
            print(md)


if __name__ == "__main__":
    main()
