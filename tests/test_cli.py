import json

from ligo_perception import __version__
from ligo_perception.cli import main


def test_public_version():
    assert __version__.startswith("1.")


def test_cli_writes_json_evidence(tmp_path):
    image = tmp_path / "sample.png"
    image.write_bytes(
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
        b"\x08\x06\x00\x00\x00\x1f\x15\xc4\x89\x00\x00\x00\nIDATx\x9cc\x00"
        b"\x01\x00\x00\x05\x00\x01\r\n-\xb4\x00\x00\x00\x00IEND\xaeB`\x82"
    )
    out = tmp_path / "evidence.json"
    assert main([str(image), "--json", str(out)]) == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["summary"]["targets"] == 1
    assert payload["summary"]["ok"] == 1
    assert payload["results"][0]["artifact"]["width"] == 1
