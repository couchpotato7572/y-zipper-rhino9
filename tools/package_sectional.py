import json
import pathlib
import zipfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
OUTPUT=ROOT.parents[1]/"outputs/Y-zipper-sectional-experimental.zip"
assert json.loads((ROOT/"tests/engine-results.json").read_text())["status"]=="PASS"
assert json.loads((ROOT/"tests/engine-targeted-results.json").read_text())["status"]=="PASS"
OUTPUT.parent.mkdir(exist_ok=True)
with zipfile.ZipFile(OUTPUT,"w",zipfile.ZIP_DEFLATED) as archive:
    for path in sorted(ROOT.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and ".git" not in path.parts and path.suffix!=".pyc":
            archive.write(path,pathlib.Path("Y-zipper-sectional-experimental")/path.relative_to(ROOT))
with zipfile.ZipFile(OUTPUT) as archive:
    assert archive.testzip() is None
    for name in ("Y-zippers.gh","Y-zippers-sectional.gh","original/Y-zippers.gh","tests/engine-summary.json"):
        assert archive.read("Y-zipper-sectional-experimental/"+name)==(ROOT/name).read_bytes()
print(json.dumps({"path":str(OUTPUT),"bytes":OUTPUT.stat().st_size}))
