"""sessions.py 시험 — 가짜 대화 기록 폴더로 (12-03 T-20 점검에서 추가).
실행: python -I -X utf8 -m pytest tests -q
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "sessions.py"


def write_session(root, name, lines, age_days=0):
    d = root / "proj"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{name}.jsonl"
    p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in lines) + "\nnot json\n", encoding="utf-8")
    if age_days:
        t = time.time() - age_days * 86400
        os.utime(p, (t, t))
    return p


def user(text, meta=False):
    o = {"type": "user", "message": {"content": text}}
    if meta:
        o["isMeta"] = True
    return o


def bot(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


def run(root, *args):
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", str(SCRIPT), "--root", str(root), *args],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def test_extracts_title_requests_last_answer(tmp_path):
    write_session(tmp_path, "aaaaaaaa-1", [
        {"type": "custom-title", "customTitle": "레이더 점검"},
        user("<system-reminder>무시</system-reminder>"),
        user("숨은 메타", meta=True),
        user("This session is being continued from a previous conversation"),
        user("공고 50건 모아줘"),
        bot("첫 답"),
        user([{"type": "text", "text": "  자소서도   봐줘 "}]),
        bot("마지막 답입니다"),
    ])
    out = run(tmp_path)
    assert "aaaaaaaa | 레이더 점검 | 요청 2개" in out
    assert " - 공고 50건 모아줘" in out and " - 자소서도 봐줘" in out
    assert "무시" not in out and "숨은 메타" not in out and "continued" not in out
    assert "마지막 답: 마지막 답입니다" in out


def test_grep_days_and_empty(tmp_path):
    write_session(tmp_path, "bbbbbbbb-1", [user("할일 정리"), bot("ok")])
    write_session(tmp_path, "cccccccc-1", [user("오래된 일"), bot("ok")], age_days=30)
    write_session(tmp_path, "dddddddd-1", [bot("사람 메시지 없음")])
    out = run(tmp_path, "--days", "14")
    assert "bbbbbbbb" in out and "cccccccc" not in out and "dddddddd" not in out
    assert "해당 대화 없음" in run(tmp_path, "--grep", "없는단어")


def test_out_file(tmp_path):
    write_session(tmp_path, "eeeeeeee-1", [user("파일로 저장"), bot("ok")])
    dest = tmp_path / "out.md"
    msg = run(tmp_path, "--out", str(dest))
    assert "저장" in msg and "파일로 저장" in dest.read_text(encoding="utf-8")
