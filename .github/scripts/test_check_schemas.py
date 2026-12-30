import pytest
from check_schemas import check, main

DRAFT = "https://json-schema.org/draft/2020-12/schema"
OPENAPI = "openapi: 3.1.0\ninfo: {title: t, version: '1'}\npaths: {}\n"


def write(folder, name, text):
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("name", "text", "kind"),
    [
        ("event.json", f'{{"$schema": "{DRAFT}", "type": "object"}}', "JSON Schema"),
        ("replay.yaml", OPENAPI, "OpenAPI"),
        ("vector.json", '{"key": "00ff"}', "읽기만 확인"),
    ],
)
def test_valid_file_passes(tmp_path, name, text, kind):
    assert check(write(tmp_path, name, text)) == kind


@pytest.mark.parametrize(
    ("name", "text"),
    [
        ("broken.json", '{"type": '),
        ("wrong_type.json", f'{{"$schema": "{DRAFT}", "type": "objct"}}'),
        ("unknown_draft.json", '{"$schema": "https://example.com/none", "type": "object"}'),
        ("no_paths.yaml", "openapi: 3.0.3\ninfo: {title: t, version: '1'}\n"),
        ("bad_indent.yaml", "a: 1\n b: 2\n"),
    ],
)
def test_broken_file_fails(tmp_path, name, text):
    write(tmp_path, name, text)
    assert main(tmp_path) == 1


def test_empty_folder_passes(tmp_path):
    assert main(tmp_path) == 0
