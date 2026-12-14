#!/usr/bin/env python3
"""Recover the exact approved Reps V3.14 fields, without resampling.
Usage: python3 tools/import_atlas_v314.py Reps-atlas-V3-14-visor.html OUTPUT_DIR
The output is a source-space atlas, not yet registered to the animated rig.
"""
import argparse
import base64
import gzip
import hashlib
import json
import math
import re
from pathlib import Path

EXPECTED = {
    "hombre": ("73dd560b1c32951b1b649ae28725129916acbd75d7027dba5be9adcea6aeab53",
               "ada46edc3049b3bc1c530d5b7a6239862ddb51348c3bf7e39d144662bc5a616b", 911331),
    "mujer": ("c6ed50cdaa3544945d3de5a0b759c391e9473c8b6d5f616928e5cecdb263735e",
              "9a625ae19d69dbdf71a50bfeafe543929e8289457ec8c71cc90aedd8387a40b6", 811752),
}

# Existing viewer exercise keys -> approved anatomical IDs. Keep joints separate.
# Broad groups are a policy for activation, not geometric approximations.
ROLES = {
    "pec": [1, 2, 3], "pecSup": [1], "deltAnt": [4], "deltLat": [5],
    "deltPost": [6], "biceps": [7, 8], "braquial": [9],
    "triceps": [10, 11, 12], "braquiorradial": [13],
    "trapSup": [16], "espalda": [17, 18, 20, 21, 22], "dorsal": [19],
    "abdomen": [23, 24], "oblicuos": [25, 26], "gluteo": [27],
    "gluteoMed": [28], "cuadriceps": [29, 30, 31],
    "aductores": [33, 34, 35], "isquios": [36, 37, 38],
    "gemelos": [39, 40], "soleo": [41],
}
UNMAPPED = [14, 15, 32, 42, 43]

def extract(source, name):
    match = re.search(r"(?m)^const " + re.escape(name) + r"=(.+);$", source)
    if not match:
        raise ValueError("Missing original V3.14 declaration: " + name)
    return json.loads(match.group(1))

def decode(obj):
    compressed = base64.b64decode(obj["data"], validate=True)
    return compressed, gzip.decompress(compressed)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def import_atlas(source, out):
    text = source.read_text(encoding="utf-8")
    config_match = re.search(r"(?ms)^const CONFIG=(\{.*?^\});$", text)
    if not config_match:
        raise ValueError("Missing approved render configuration")
    render_config = json.loads(config_match.group(1))["render"]
    shader_start = text.index("vec2 cell(vec3 i)")
    shader_end = text.index("void main()", shader_start)
    shader_template = text[shader_start:shader_end]
    if "float anatomy(vec3 p,float d)" not in shader_template:
        raise ValueError("Missing approved anatomical boundary functions")
    labels = extract(text, "labels")
    assets = extract(text, "assets")
    fields = extract(text, "anatomicalFields")
    if len(labels) != 44 or set(assets) != set(EXPECTED) or set(fields) != set(EXPECTED):
        raise ValueError("Wrong atlas version or incomplete anatomy")
    manifest = {"version": "3.14", "coordinateSpace": "original centered static mesh",
                "registeredToRig": False, "labels": labels, "roleMap": ROLES,
                "sourceHtmlSha256": digest(source.read_bytes()),
                "renderConfig": render_config,
                "shaderTemplate": "anatomy-source.glsl.txt",
                "fieldCoordinates": "abs(x), y, z; centered unit-height source pose",
                "fieldIndex": "x + nx * (y + ny * z)",
                "unmappedIds": UNMAPPED, "models": {}}
    files = {"anatomy-source.glsl.txt": shader_template.encode("utf-8")}
    for name, (mesh_hash, field_hash, count) in EXPECTED.items():
        asset, field = assets[name], fields[name]
        mesh_gz, mesh = decode(asset)
        field_gz, raw = decode(field)
        dims = field["dims"]
        if dims != [101, 409, 93] or field["step"] != 0.0025:
            raise ValueError(name + ": unexpected grid")
        if asset["count"] != count or len(mesh) != count * 12 or digest(mesh) != mesh_hash:
            raise ValueError(name + ": wrong source mesh")
        if len(raw) != math.prod(dims) * 2 or digest(raw) != field_hash:
            raise ValueError(name + ": wrong field")
        if set(raw[::2]) != set(range(44)):
            raise ValueError(name + ": missing or invalid anatomical ID")
        mesh_name, field_name = name + ".mesh.gz", name + ".field.gz"
        files[mesh_name], files[field_name] = mesh_gz, field_gz
        manifest["models"][name] = {
            "mesh": mesh_name, "field": field_name, "count": count,
            "meshSha256": mesh_hash, "fieldSha256": field_hash,
            "dims": dims, "origin": field["origin"], "step": field["step"],
            "distanceMax": field["distanceMax"], "fieldLayout": "uint8 label, uint8 distance",
            "meshLayout": {"strideBytes": 12, "position": "3 little-endian int16 at byte 0, normalized by 32767",
                           "normal": "3 signed int8 at byte 6, normalized by 127",
                           "unusedBytes": [9, 10, 11], "primitive": "non-indexed triangles"},
        }
    # Write only after both models have passed validation.
    out.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (out / name).write_bytes(data)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    result = import_atlas(args.source, args.out)
    print("Verified source fields: " + ", ".join(result["models"]) + "; 43 anatomical IDs each.")
