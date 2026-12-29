#!/usr/bin/env python3
"""Generates bson/corpus_tests.blood from the official MongoDB BSON corpus.

The corpus lives in mongodb/specifications under CC BY-NC-SA 3.0, so neither it nor the generated
tests are committed to this MIT repository. Run this, then `blood test -k corpus`.
"""
import json, os, tempfile, urllib.request

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cache = tempfile.mkdtemp(prefix="bson-corpus-")
api = "https://api.github.com/repos/mongodb/specifications/contents/source/bson-corpus/tests"
listing = json.load(urllib.request.urlopen(api))
for entry in listing:
    urllib.request.urlretrieve(entry["download_url"], os.path.join(cache, entry["name"]))
import glob
out=['''/// The official MongoDB BSON corpus (mongodb/specifications, `source/bson-corpus/tests`).
/// Generated; do not edit by hand. Every `valid` case must decode and re-encode to its canonical
/// bytes, and every `decodeErrors` case must be refused.
namespace mongo.bson

/// Whether `hex` decodes and encodes back to exactly `want`.
priv fn reencodes(hex: str, want: str) -> bool {
    let bytes = try std.enc.hex_decode_vec(hex)
    if bytes is .Ok(b) {
        let doc = try Document.from_bytes(b)
        if doc is .Ok(d) {
            let enc = try d.to_bytes()
            if enc is .Ok(out) { return std.enc.hex_str(out) == want }
        }
    }
    false
}

priv fn joined(items: Vec<str>) -> str {
    let out: str = ""
    for i in items {
        out.push(i)
        out.push(", ")
    }
    out
}

priv fn refused(hex: str) -> bool {
    let bytes = try std.enc.hex_decode_vec(hex)
    if bytes is .Ok(b) {
        let doc = try Document.from_bytes(b)
        return doc is .Err(_)
    }
    false
}
''']
for f in sorted(glob.glob(os.path.join(cache,'*.json'))):
    d=json.load(open(f)); name=os.path.basename(f)[:-5]
    v=d.get('valid',[])
    if v:
        lines=[]
        for i,c in enumerate(v):
            can=c['canonical_bson'].lower()
            lines.append(f'    if !reencodes("{can}", "{can}") {{ failed.push("#{i} canonical") }}')
            if 'degenerate_bson' in c:
                lines.append(f'    if !reencodes("{c["degenerate_bson"].lower()}", "{can}") {{ failed.push("#{i} degenerate") }}')
        out.append(f'test "corpus valid: {name}" {{\n    let failed: Vec<str> = []\n'+"\n".join(lines)+'\n    let report = joined(failed)\n    assert report == ""\n}\n')
    e=d.get('decodeErrors',[])
    if e:
        lines=[f'    if !refused("{c["bson"].lower()}") {{ failed.push("#{i}") }}' for i,c in enumerate(e)]
        out.append(f'test "corpus errors: {name}" {{\n    let failed: Vec<str> = []\n'+"\n".join(lines)+'\n    let report = joined(failed)\n    assert report == ""\n}\n')
open(os.path.join(root,'bson','corpus_tests.blood'),'w').write("\n".join(out))
