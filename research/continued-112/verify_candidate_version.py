"""Check the exact release identity early, before expensive build jobs."""
import json
from pathlib import Path
import re
import sys
import tomllib

root=Path(sys.argv[1])
expected=sys.argv[2]
def package_version(path,name):
    data=tomllib.loads((root/path).read_text(encoding="utf-8"))
    values=data.get("package", [])
    if isinstance(values, dict):
        values=[values]
    matches=[entry["version"] for entry in values if entry.get("name")==name and "source" not in entry]
    assert len(matches)==1, (path,name,matches)
    return matches[0]

# Match the stable heading rule in scripts/build-release.ps1 exactly.
heading=re.search(r"^## (\d\S*)", (root/"CHANGELOG.md").read_text(encoding="utf-8"), re.MULTILINE)
versions={
    "apps/larp/Cargo.toml":package_version("apps/larp/Cargo.toml","larp"),
    "Cargo.lock:larp":package_version("Cargo.lock","larp"),
    "launcher/src-tauri/Cargo.toml":package_version("launcher/src-tauri/Cargo.toml","larp-launcher"),
    "launcher/src-tauri/Cargo.lock:larp-launcher":package_version("launcher/src-tauri/Cargo.lock","larp-launcher"),
    "launcher/package.json":json.loads((root/"launcher/package.json").read_text(encoding="utf-8"))["version"],
    "launcher/src-tauri/tauri.conf.json":json.loads((root/"launcher/src-tauri/tauri.conf.json").read_text(encoding="utf-8"))["version"],
    "CHANGELOG.md":heading.group(1) if heading else None,
}
assert re.fullmatch(r"\d+\.\d+\.\d+", expected),expected
assert all(v==expected for v in versions.values()),versions
print("Verified exact candidate version across runtime, launcher, lockfiles and changelog:",expected)
