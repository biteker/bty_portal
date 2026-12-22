#!/usr/bin/env python3
"""
5. Sınıf BTY Yerel Ağ (LAN) Öğrenci & Öğretmen Portalı
- Sıfır harici bağımlılık (yalnızca Python 3 standart kütüphanesi + SQLite)
- 18 Bilgisayar / 36 Öğrenci için Ortak Oturum (Sürücü - Kılavuz)
- Otomatik Değerlendirme + 2 Düzeltme Hakkı (Toplam 3 Deneme)
"""

import base64
import csv
import io
import json
import mimetypes
import os
import re
import secrets
import socket
import sqlite3
import sys
import threading
import urllib.parse
from datetime import datetime, timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
UPLOADS_DIR = BASE_DIR / "uploads"
DB_PATH = BASE_DIR / "portal.db"
CURRICULUM_PATH = BASE_DIR / "curriculum.json"

DEFAULT_PORT = int(os.environ.get("PORT", "8000"))
MAX_ATTEMPTS = 3  # 1 ilk gönderim + 2 düzeltme hakkı
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB
PC_COUNT = 18
SESSION_TIMEOUT_SECONDS = 300  # 5 dk sinyal gelmezse bilgisayar çevrimdışı sayılır

TEACHER_PIN = os.environ.get("TEACHER_PIN") or f"{secrets.randbelow(900000) + 100000}"
TEACHER_TOKENS = set()
DB_LOCK = threading.Lock()


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def is_session_fresh(updated_at: str) -> bool:
    if not updated_at:
        return False
    try:
        dt = datetime.strptime(updated_at, "%Y-%m-%d %H:%M:%S")
        return (datetime.now() - dt).total_seconds() <= SESSION_TIMEOUT_SECONDS
    except ValueError:
        return False


def tr_lower(text: str) -> str:
    """Türkçe karakter duyarlı küçük harfe çevirme."""
    if not text:
        return ""
    return (
        text.replace("İ", "i")
        .replace("I", "ı")
        .lower()
        .strip()
    )


def load_curriculum() -> dict:
    with open(CURRICULUM_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_curriculum(curriculum: dict):
    backups_dir = BASE_DIR / "backups"
    backups_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = backups_dir / f"curriculum_{ts}.json"
    if CURRICULUM_PATH.exists():
        backup_path.write_bytes(CURRICULUM_PATH.read_bytes())
    tmp_path = BASE_DIR / "curriculum.json.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(curriculum, f, ensure_ascii=False, indent=2)
    os.replace(tmp_path, CURRICULUM_PATH)


def week_info_from_ts(ts: str):
    """'YYYY-MM-DD HH:MM:SS' -> (monday_iso, 'DD.MM - DD.MM.YYYY')"""
    if not ts:
        return "", ""
    try:
        dt = datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S")
        monday = dt - timedelta(days=dt.weekday())
        sunday = monday + timedelta(days=6)
        key = monday.strftime("%Y-%m-%d")
        label = f"{monday.strftime('%d.%m')} – {sunday.strftime('%d.%m.%Y')}"
        return key, label
    except ValueError:
        return "", ""


def short_act_label(act: dict) -> str:
    code = (act.get("code") or "").strip()
    m = re.search(r"(\d+)", code)
    if m:
        return f"E{m.group(1)}"
    if "tema" in tr_lower(code) or "değerlendirme" in tr_lower(act.get("title", "")):
        return "TSD"
    if "performans" in tr_lower(code) or "performans" in tr_lower(act.get("title", "")):
        return "PG"
    return act["id"].upper()


def get_activity_by_id(curriculum: dict, activity_id: str):
    for theme in curriculum.get("themes", []):
        for act in theme.get("activities", []):
            if act["id"] == activity_id:
                return theme, act
    return None, None


DEFAULT_COMPUTERS = [
    ("PC-01", "OGR01", "192.168.23.254"),
    ("PC-02", "OGR02", "192.168.23.253"),
    ("PC-03", "OGR03", "192.168.23.252"),
    ("PC-04", "OGR04", "192.168.23.251"),
    ("PC-05", "OGR05", "192.168.23.250"),
    ("PC-06", "OGR06", "192.168.23.248"),
    ("PC-07", "OGR07", "192.168.23.247"),
    ("PC-08", "OGR08", "192.168.23.246"),
    ("PC-09", "OGR09", "192.168.23.245"),
    ("PC-10", "OGR10", "192.168.23.236"),
    ("PC-11", "OGR11", "192.168.23.244"),
    ("PC-12", "OGR12", "192.168.23.242"),
    ("PC-13", "OGR13", "192.168.23.243"),
    ("PC-14", "OGR14", "192.168.23.241"),
    ("PC-15", "OGR15", "192.168.23.240"),
    ("PC-16", "OGR16", "192.168.23.239"),
    ("PC-17", "OGR17", "192.168.23.238"),
    ("PC-18", "OGR18", "192.168.23.237"),
]


def make_pair_key(driver_name: str, navigator_name: str) -> tuple:
    return tuple(sorted([tr_lower(driver_name), tr_lower(navigator_name)]))


def init_db():
    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    with DB_LOCK:
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS classes (
                name TEXT PRIMARY KEY
            );
            CREATE TABLE IF NOT EXISTS computers (
                pc_no TEXT PRIMARY KEY,
                label TEXT NOT NULL,
                ip_address TEXT
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS activity_state (
                activity_id TEXT PRIMARY KEY,
                active INTEGER NOT NULL
            );
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_name TEXT NOT NULL,
                pc_no TEXT NOT NULL,
                driver_name TEXT NOT NULL,
                navigator_name TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(class_name, pc_no)
            );
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                class_name TEXT NOT NULL,
                pc_no TEXT NOT NULL,
                activity_id TEXT NOT NULL,
                driver_name TEXT NOT NULL,
                navigator_name TEXT NOT NULL,
                attempt_no INTEGER NOT NULL,
                max_attempts INTEGER NOT NULL,
                score INTEGER NOT NULL,
                max_score INTEGER NOT NULL,
                passed INTEGER NOT NULL,
                answers_json TEXT NOT NULL,
                feedback_json TEXT NOT NULL,
                file_name TEXT,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_sub_lookup
                ON submissions (class_name, pc_no, activity_id);
            """
        )
        cur.execute("SELECT COUNT(*) FROM classes")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT OR IGNORE INTO classes (name) VALUES (?)",
                [("5/A",), ("5/B",), ("5/C",), ("5/D",)],
            )
        cur.execute("SELECT COUNT(*) FROM computers")
        if cur.fetchone()[0] == 0:
            cur.executemany(
                "INSERT OR IGNORE INTO computers (pc_no, label, ip_address) VALUES (?, ?, ?)",
                DEFAULT_COMPUTERS,
            )
        conn.commit()
        conn.close()


def get_setting(key: str, default: str = "") -> str:
    with DB_LOCK:
        conn = get_db()
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        conn.close()
    return row["value"] if row else default


def get_computers_list() -> list:
    with DB_LOCK:
        conn = get_db()
        rows = conn.execute("SELECT pc_no, label, ip_address FROM computers ORDER BY pc_no").fetchall()
        conn.close()
    return [dict(r) for r in rows]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_activity_active_map() -> dict:
    with DB_LOCK:
        conn = get_db()
        rows = conn.execute("SELECT activity_id, active FROM activity_state").fetchall()
        conn.close()
    return {r["activity_id"]: bool(r["active"]) for r in rows}


def is_activity_active(act: dict, state_map: dict) -> bool:
    if act["id"] in state_map:
        return state_map[act["id"]]
    return bool(act.get("default_active", False))


def sanitize_activity_for_student(act: dict) -> dict:
    """Cevap anahtarlarını öğrenciye göndermeden etkinliği hazırlar."""
    clean = {
        "id": act["id"],
        "code": act.get("code", ""),
        "title": act["title"],
        "page": act.get("page"),
        "type": act["type"],
        "instructions": act.get("instructions", ""),
        "is_skeleton": bool(act.get("is_skeleton", False)),
    }
    t = act["type"]
    if t == "matching":
        clean["options"] = act.get("options", [])
        clean["items"] = [{"id": it["id"], "prompt": it["prompt"]} for it in act.get("items", [])]
    elif t == "true_false":
        clean["items"] = [{"id": it["id"], "statement": it["statement"]} for it in act.get("items", [])]
    elif t == "mcq":
        clean["items"] = [
            {"id": it["id"], "question": it["question"], "options": it["options"]}
            for it in act.get("items", [])
        ]
    elif t == "ordering":
        clean["steps"] = act.get("shuffled_steps") or act.get("steps", [])
    elif t == "keywords":
        clean["items"] = [
            {
                "id": it["id"],
                "prompt": it["prompt"],
                "min_words": it.get("min_words", 4),
                "hint": it.get("hint", ""),
            }
            for it in act.get("items", [])
        ]
    elif t == "file_checklist":
        clean["allowed_extensions"] = act.get("allowed_extensions", [])
        clean["require_file"] = bool(act.get("require_file", True))
        clean["checklist"] = act.get("checklist", [])
    elif t == "skeleton":
        clean["prompts"] = act.get(
            "prompts",
            [
                "Kitaptaki etkinliği inceledikten sonra grubunuzun ortak yanıtını / özetini yazınız."
            ],
        )
        clean["allow_file"] = bool(act.get("allow_file", True))
    return clean


def grade_activity(act: dict, answers: dict, attempt_no: int, max_attempts: int, uploaded_file: str = None):
    """
    Etkinliği otomatik değerlendirir.
    - attempt_no < max_attempts ve tam puan değilse doğru cevapları gizler, ipucu verir.
    - attempt_no >= max_attempts veya tam puansa kesin sonucu ve doğru cevapları gösterir.
    """
    t = act["type"]
    reveal_answers = False
    details = []
    score = 0
    max_score = 100

    if t == "matching":
        items = act.get("items", [])
        correct_count = 0
        for it in items:
            ans = (answers.get(it["id"]) or "").strip()
            ok = tr_lower(ans) == tr_lower(it["correct"])
            if ok:
                correct_count += 1
            details.append(
                {
                    "id": it["id"],
                    "ok": ok,
                    "hint": it.get("hint", "Kitaptaki ilgili tabloyu tekrar inceleyiniz."),
                    "correct_answer": it["correct"],
                }
            )
        max_score = 100
        score = round((correct_count / len(items)) * 100) if items else 100
        passed = correct_count == len(items)

    elif t == "true_false":
        items = act.get("items", [])
        correct_count = 0
        for it in items:
            ans = (answers.get(it["id"]) or "").strip().upper()
            ok = ans == it["correct"].upper()
            if ok:
                correct_count += 1
            details.append(
                {
                    "id": it["id"],
                    "ok": ok,
                    "hint": it.get("hint", "Kitaptaki bilgi kutusunu tekrar okuyunuz."),
                    "correct_answer": "Doğru" if it["correct"].upper() == "D" else "Yanlış",
                }
            )
        max_score = 100
        score = round((correct_count / len(items)) * 100) if items else 100
        passed = correct_count == len(items)

    elif t == "mcq":
        items = act.get("items", [])
        correct_count = 0
        for it in items:
            raw = answers.get(it["id"])
            try:
                ans_idx = int(raw)
            except (TypeError, ValueError):
                ans_idx = -1
            ok = ans_idx == int(it["correct"])
            if ok:
                correct_count += 1
            details.append(
                {
                    "id": it["id"],
                    "ok": ok,
                    "hint": it.get("hint", "Seçenekleri kitapla karşılaştırarak tekrar düşününüz."),
                    "correct_answer": it["options"][int(it["correct"])],
                }
            )
        max_score = 100
        score = round((correct_count / len(items)) * 100) if items else 100
        passed = correct_count == len(items)

    elif t == "ordering":
        correct_order = act.get("correct_order", [])
        given = answers.get("order") or []
        correct_count = 0
        for idx, expected_id in enumerate(correct_order):
            actual_id = given[idx] if idx < len(given) else None
            ok = actual_id == expected_id
            if ok:
                correct_count += 1
            details.append(
                {
                    "id": str(idx + 1),
                    "ok": ok,
                    "hint": f"{idx + 1}. adımın sırasını tekrar kontrol ediniz.",
                    "correct_answer": expected_id,
                }
            )
        max_score = 100
        score = round((correct_count / len(correct_order)) * 100) if correct_order else 100
        passed = correct_count == len(correct_order)

    elif t == "keywords":
        items = act.get("items", [])
        total_ratio = 0.0
        all_ok = True
        for it in items:
            text = (answers.get(it["id"]) or "").strip()
            norm = tr_lower(text)
            words = [w for w in re.split(r"\s+", norm) if w]
            min_words = int(it.get("min_words", 4))
            kw_groups = it.get("keywords", [])
            # Her keyword grubu string veya eş anlamlı listesi olabilir
            matched = 0
            for kw in kw_groups:
                if isinstance(kw, list):
                    if any(tr_lower(k) in norm for k in kw):
                        matched += 1
                else:
                    if tr_lower(kw) in norm:
                        matched += 1
            min_match = int(it.get("min_keywords", max(1, len(kw_groups) // 2)))
            words_ok = len(words) >= min_words
            kw_ok = matched >= min_match if kw_groups else words_ok
            ok = words_ok and kw_ok
            if not ok:
                all_ok = False
            ratio = 1.0 if ok else (0.5 if (words_ok or matched > 0) else 0.0)
            total_ratio += ratio

            if not words_ok:
                hint = f"Yanıtınız çok kısa. En az {min_words} kelimelik açıklama yazınız."
            elif not kw_ok:
                hint = it.get("hint", "Kitaptaki temel kavramları yanıtınıza eklemeyi deneyiniz.")
            else:
                hint = "Harika açıklama!"

            details.append(
                {
                    "id": it["id"],
                    "ok": ok,
                    "hint": hint,
                    "correct_answer": it.get("sample_answer", "Temel kavramları içeren özgün açıklama."),
                }
            )
        max_score = 100
        score = round((total_ratio / len(items)) * 100) if items else 100
        passed = all_ok

    elif t == "file_checklist":
        require_file = bool(act.get("require_file", True))
        checklist = act.get("checklist", [])
        checked = answers.get("checklist") or []
        file_ok = (not require_file) or bool(uploaded_file)
        checked_count = sum(1 for c in checklist if c["id"] in checked)
        checklist_ok = checked_count == len(checklist)

        file_pts = 50 if require_file else 0
        cl_pts = 50 if require_file else 100
        score = (file_pts if file_ok else 0) + (
            round((checked_count / len(checklist)) * cl_pts) if checklist else cl_pts
        )
        passed = file_ok and checklist_ok
        details.append(
            {
                "id": "file",
                "ok": file_ok,
                "hint": "Lütfen hazırladığınız dijital ürün dosyasını yükleyiniz." if not file_ok else "Dosya başarıyla yüklendi.",
                "correct_answer": "Dosya teslimi",
            }
        )
        details.append(
            {
                "id": "checklist",
                "ok": checklist_ok,
                "hint": f"Öz-değerlendirme maddelerinin tamamını kontrol ediniz ({checked_count}/{len(checklist)})."
                if not checklist_ok
                else "Tüm kontrol maddeleri tamamlandı!",
                "correct_answer": "Tüm maddeler işaretli",
            }
        )

    else:  # skeleton
        text = (answers.get("response") or "").strip()
        words = [w for w in re.split(r"\s+", text) if w]
        ok = len(words) >= 5 or bool(uploaded_file)
        score = 100 if ok else 0
        passed = ok
        details.append(
            {
                "id": "response",
                "ok": ok,
                "hint": "Lütfen en az 5 kelimelik ortak bir yanıt yazınız veya çalışma dosyanızı yükleyiniz."
                if not ok
                else "Ortak çalışmanız kaydedildi!",
                "correct_answer": "Tamamlandı",
            }
        )

    reveal_answers = passed or (attempt_no >= max_attempts)
    sanitized_details = []
    for d in details:
        item = {"id": d["id"], "ok": d["ok"], "hint": d["hint"]}
        if reveal_answers:
            item["correct_answer"] = d["correct_answer"]
        sanitized_details.append(item)

    remaining = max(0, max_attempts - attempt_no)
    if passed:
        summary = f"Tebrikler! {score}/100 puan ile etkinliği başarıyla tamamladınız."
    elif remaining > 0:
        summary = (
            f"Şu anki puanınız: {score}/100. Hatalı bölümleri kitapla kontrol edip "
            f"düzeltebilirsiniz. Kalan düzeltme hakkınız: {remaining}"
        )
    else:
        summary = (
            f"Tüm deneme haklarınız tamamlandı. Son puanınız: {score}/100. "
            f"Doğru cevapları aşağıda inceleyebilirsiniz."
        )

    return {
        "score": score,
        "max_score": max_score,
        "passed": passed,
        "attempt_no": attempt_no,
        "max_attempts": max_attempts,
        "remaining_attempts": remaining,
        "reveal_answers": reveal_answers,
        "summary": summary,
        "details": sanitized_details,
        "suggest_role_swap": passed or remaining == 0,
    }


def get_lan_ips():
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ips.add(s.getsockname()[0])
        s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith("127."):
                ips.add(ip)
    except Exception:
        pass
    return sorted(ips)


class PortalHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        # Terminali temiz tutmak için sadece hataları veya önemli istekleri logla
        if args and str(args[1]).startswith(("4", "5")):
            sys.stderr.write(f"[{now_iso()}] {self.address_string()} - {format % args}\n")

    def send_json(self, data, status=HTTPStatus.OK):
        raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def send_file_response(self, path: Path, download_name: str = None):
        if not path.exists() or not path.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Dosya bulunamadı")
            return
        mime, _ = mimetypes.guess_type(str(path))
        if not mime:
            mime = "application/octet-stream"
        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") or mime == "application/javascript" else ""))
        self.send_header("Content-Length", str(len(data)))
        if download_name:
            self.send_header("Content-Disposition", f'attachment; filename="{download_name}"')
        self.end_headers()
        self.wfile.write(data)

    def read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length > MAX_UPLOAD_BYTES + 2 * 1024 * 1024:
            return None
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return None

    def is_teacher_authorized(self, query_params=None) -> bool:
        token = self.headers.get("X-Teacher-Token", "").strip()
        if token and token in TEACHER_TOKENS:
            return True
        if query_params:
            q_token = (query_params.get("token") or [""])[0]
            if q_token in TEACHER_TOKENS:
                return True
        return False

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        qs = urllib.parse.parse_qs(parsed.query)

        # Statik sayfalar
        if path in ("/", "/index.html"):
            return self.send_file_response(STATIC_DIR / "index.html")
        if path in ("/ogretmen", "/ogretmen/", "/teacher.html"):
            return self.send_file_response(STATIC_DIR / "teacher.html")
        if path.startswith("/static/"):
            rel = path[len("/static/"):]
            target = (STATIC_DIR / rel).resolve()
            if str(target).startswith(str(STATIC_DIR.resolve())):
                return self.send_file_response(target)
            return self.send_error(HTTPStatus.FORBIDDEN)

        # Genel API
        if path == "/api/config":
            client_ip = self.client_address[0]
            with DB_LOCK:
                conn = get_db()
                classes = [r["name"] for r in conn.execute("SELECT name FROM classes ORDER BY name").fetchall()]
                computers = [dict(r) for r in conn.execute("SELECT pc_no, label, ip_address FROM computers ORDER BY pc_no").fetchall()]
                row_cls = conn.execute("SELECT value FROM settings WHERE key = 'active_class'").fetchone()
                conn.close()
            detected_pc = next((c for c in computers if c["ip_address"] and c["ip_address"].strip() == client_ip), None)
            locked_class = row_cls["value"] if row_cls else ""
            active_session = None
            if detected_pc:
                with DB_LOCK:
                    conn = get_db()
                    if locked_class:
                        srow = conn.execute(
                            "SELECT * FROM sessions WHERE pc_no = ? AND class_name = ? ORDER BY updated_at DESC LIMIT 1",
                            (detected_pc["pc_no"], locked_class),
                        ).fetchone()
                    else:
                        srow = conn.execute(
                            "SELECT * FROM sessions WHERE pc_no = ? ORDER BY updated_at DESC LIMIT 1",
                            (detected_pc["pc_no"],),
                        ).fetchone()
                    conn.close()
                if srow and is_session_fresh(srow["updated_at"]):
                    active_session = {
                        "class_name": srow["class_name"],
                        "pc_no": srow["pc_no"],
                        "driver_name": srow["driver_name"],
                        "navigator_name": srow["navigator_name"],
                        "updated_at": srow["updated_at"],
                    }
            return self.send_json(
                {
                    "classes": classes,
                    "computers": computers,
                    "pc_count": len(computers),
                    "max_attempts": MAX_ATTEMPTS,
                    "client_ip": client_ip,
                    "detected_pc": detected_pc,
                    "locked_class": locked_class,
                    "active_session": active_session,
                }
            )

        # Öğrenci müfredat ve ilerleme
        if path == "/api/student/curriculum":
            class_name = (qs.get("class_name") or [""])[0].strip()
            pc_no = (qs.get("pc_no") or [""])[0].strip()
            driver_name = (qs.get("driver_name") or [""])[0].strip()
            navigator_name = (qs.get("navigator_name") or [""])[0].strip()
            target_pair = make_pair_key(driver_name, navigator_name) if (driver_name and navigator_name) else None
            curriculum = load_curriculum()
            state_map = get_activity_active_map()

            latest_by_act = {}
            if class_name and pc_no:
                with DB_LOCK:
                    conn = get_db()
                    rows = conn.execute(
                        """
                        SELECT * FROM submissions
                        WHERE class_name = ? AND pc_no = ?
                        ORDER BY id ASC
                        """,
                        (class_name, pc_no),
                    ).fetchall()
                    conn.close()
                for r in rows:
                    latest_by_act[r["activity_id"]] = {
                        "attempt_no": r["attempt_no"],
                        "max_attempts": r["max_attempts"],
                        "remaining_attempts": max(0, r["max_attempts"] - r["attempt_no"]),
                        "score": r["score"],
                        "max_score": r["max_score"],
                        "passed": bool(r["passed"]),
                        "answers": json.loads(r["answers_json"]),
                        "feedback": json.loads(r["feedback_json"]),
                        "file_name": r["file_name"],
                        "created_at": r["created_at"],
                    }

            themes_out = []
            for theme in curriculum.get("themes", []):
                acts_out = []
                for act in theme.get("activities", []):
                    if not is_activity_active(act, state_map):
                        continue
                    item = sanitize_activity_for_student(act)
                    item["submission"] = latest_by_act.get(act["id"])
                    acts_out.append(item)
                themes_out.append(
                    {
                        "id": theme["id"],
                        "title": theme["title"],
                        "pages": theme.get("pages", ""),
                        "active_count": len(acts_out),
                        "total_count": len(theme.get("activities", [])),
                        "activities": acts_out,
                    }
                )
            return self.send_json({"themes": themes_out})

        # Öğretmen API'leri
        if path == "/api/teacher/curriculum":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            curriculum = load_curriculum()
            state_map = get_activity_active_map()
            out = []
            for theme in curriculum.get("themes", []):
                acts = []
                for act in theme.get("activities", []):
                    acts.append(
                        {
                            "id": act["id"],
                            "code": act.get("code", ""),
                            "title": act["title"],
                            "page": act.get("page"),
                            "type": act["type"],
                            "is_skeleton": bool(act.get("is_skeleton", False)),
                            "active": is_activity_active(act, state_map),
                        }
                    )
                out.append(
                    {
                        "id": theme["id"],
                        "title": theme["title"],
                        "pages": theme.get("pages", ""),
                        "activities": acts,
                    }
                )
            return self.send_json({"themes": out})

        if path == "/api/teacher/dashboard":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            curriculum = load_curriculum()
            state_map = get_activity_active_map()
            active_act_ids = [
                act["id"]
                for th in curriculum.get("themes", [])
                for act in th.get("activities", [])
                if is_activity_active(act, state_map)
            ]

            with DB_LOCK:
                conn = get_db()
                if class_name:
                    sess_rows = conn.execute(
                        "SELECT * FROM sessions WHERE class_name = ?", (class_name,)
                    ).fetchall()
                    sub_rows = conn.execute(
                        "SELECT * FROM submissions WHERE class_name = ? ORDER BY id ASC",
                        (class_name,),
                    ).fetchall()
                else:
                    sess_rows = conn.execute("SELECT * FROM sessions").fetchall()
                    sub_rows = conn.execute("SELECT * FROM submissions ORDER BY id ASC").fetchall()
                conn.close()

            sess_by_pc = {}
            for r in sess_rows:
                if not is_session_fresh(r["updated_at"]):
                    continue
                prev = sess_by_pc.get(r["pc_no"])
                if not prev or r["updated_at"] > prev["updated_at"]:
                    sess_by_pc[r["pc_no"]] = dict(r)

            # Her (class_name, pc_no, activity_id) için en son gönderimi al
            latest_subs = {}
            for r in sub_rows:
                key = (r["class_name"], r["pc_no"], r["activity_id"])
                latest_subs[key] = dict(r)

            computers = get_computers_list()
            locked_class = get_setting("active_class", "")
            active_acts = [
                {
                    "id": act["id"],
                    "code": act.get("code", ""),
                    "title": act["title"],
                    "short": short_act_label(act),
                    "page": act.get("page"),
                }
                for th in curriculum.get("themes", [])
                for act in th.get("activities", [])
                if is_activity_active(act, state_map)
            ]
            pc_grid = []
            for comp in computers:
                pc_id = comp["pc_no"]
                s = sess_by_pc.get(pc_id)
                pc_subs = [
                    v for (c, p, a), v in latest_subs.items()
                    if p == pc_id and (not class_name or c == class_name)
                ]
                sub_by_act = {v["activity_id"]: v for v in pc_subs}
                active_statuses = []
                for aa in active_acts:
                    v = sub_by_act.get(aa["id"])
                    if not v:
                        st_code = "none"
                    elif v["passed"]:
                        st_code = "passed"
                    elif v["attempt_no"] >= v["max_attempts"]:
                        st_code = "failed"
                    else:
                        st_code = "retry"
                    active_statuses.append(
                        {
                            "id": aa["id"],
                            "short": aa["short"],
                            "title": f"{aa['code']} {aa['title']}".strip(),
                            "status": st_code,
                            "score": v["score"] if v else None,
                            "attempt_no": v["attempt_no"] if v else 0,
                            "max_attempts": v["max_attempts"] if v else MAX_ATTEMPTS,
                        }
                    )
                completed = sum(1 for v in pc_subs if v["passed"])
                attempted = len(pc_subs)
                avg_score = round(sum(v["score"] for v in pc_subs) / attempted) if attempted else 0
                pc_grid.append(
                    {
                        "pc_no": pc_id,
                        "label": comp["label"],
                        "ip_address": comp["ip_address"] or "",
                        "online": s is not None,
                        "class_name": s["class_name"] if s else class_name,
                        "driver_name": s["driver_name"] if s else "",
                        "navigator_name": s["navigator_name"] if s else "",
                        "updated_at": s["updated_at"] if s else "",
                        "completed": completed,
                        "attempted": attempted,
                        "avg_score": avg_score,
                        "active_statuses": active_statuses,
                    }
                )

            # Zorlanılan etkinlik analizi
            act_stats = {}
            for (c, p, aid), v in latest_subs.items():
                st = act_stats.setdefault(aid, {"activity_id": aid, "count": 0, "sum_score": 0, "passed": 0, "sum_attempts": 0})
                st["count"] += 1
                st["sum_score"] += v["score"]
                st["passed"] += 1 if v["passed"] else 0
                st["sum_attempts"] += v["attempt_no"]

            act_titles = {
                act["id"]: f"{act.get('code', '')} {act['title']} (s.{act.get('page', '-')})"
                for th in curriculum.get("themes", [])
                for act in th.get("activities", [])
            }
            stats_list = []
            for aid, st in act_stats.items():
                stats_list.append(
                    {
                        "activity_id": aid,
                        "title": act_titles.get(aid, aid),
                        "submissions": st["count"],
                        "avg_score": round(st["sum_score"] / st["count"]),
                        "pass_rate": round((st["passed"] / st["count"]) * 100),
                        "avg_attempts": round(st["sum_attempts"] / st["count"], 1),
                    }
                )
            stats_list.sort(key=lambda x: x["avg_score"])

            return self.send_json(
                {
                    "active_activity_count": len(active_act_ids),
                    "active_activities": active_acts,
                    "online_pcs": sum(1 for x in pc_grid if x["online"]),
                    "pc_total": len(pc_grid),
                    "locked_class": locked_class,
                    "total_submissions": len(latest_subs),
                    "pc_grid": pc_grid,
                    "activity_stats": stats_list,
                }
            )

        if path == "/api/teacher/activity":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            act_id = (qs.get("id") or [""])[0].strip()
            curriculum = load_curriculum()
            theme, act = get_activity_by_id(curriculum, act_id)
            if not act:
                return self.send_json({"error": "Etkinlik bulunamadı"}, HTTPStatus.NOT_FOUND)
            return self.send_json(
                {
                    "theme": {"id": theme["id"], "title": theme["title"]},
                    "activity": act,
                }
            )

        if path == "/api/teacher/matrix":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            scope = (qs.get("scope") or ["active"])[0].strip()
            theme_id_str = (qs.get("theme_id") or ["1"])[0].strip()
            selected_week = (qs.get("week") or [""])[0].strip()

            curriculum = load_curriculum()
            state_map = get_activity_active_map()
            computers = get_computers_list()

            with DB_LOCK:
                conn = get_db()
                if class_name:
                    sess_rows = conn.execute(
                        "SELECT * FROM sessions WHERE class_name = ?", (class_name,)
                    ).fetchall()
                    sub_rows = conn.execute(
                        "SELECT * FROM submissions WHERE class_name = ? ORDER BY id ASC",
                        (class_name,),
                    ).fetchall()
                else:
                    sess_rows = conn.execute("SELECT * FROM sessions").fetchall()
                    sub_rows = conn.execute("SELECT * FROM submissions ORDER BY id ASC").fetchall()
                conn.close()

            # PC son bilinen isimler (önce submissionlardan, sonra aktif sessionlardan)
            pc_names = {}
            weeks_map = {}
            week_act_ids = {}
            latest_by_pc_act = {}

            for r in sub_rows:
                pc = r["pc_no"]
                aid = r["activity_id"]
                pc_names[pc] = {
                    "driver_name": r["driver_name"],
                    "navigator_name": r["navigator_name"],
                    "class_name": r["class_name"],
                }
                wkey, wlabel = week_info_from_ts(r["created_at"])
                if wkey:
                    weeks_map[wkey] = wlabel
                    week_act_ids.setdefault(wkey, set()).add(aid)
                latest_by_pc_act[(pc, aid)] = dict(r)

            for r in sess_rows:
                pc = r["pc_no"]
                if is_session_fresh(r["updated_at"]) or pc not in pc_names:
                    pc_names[pc] = {
                        "driver_name": r["driver_name"],
                        "navigator_name": r["navigator_name"],
                        "class_name": r["class_name"],
                    }

            available_weeks = [
                {"key": k, "label": weeks_map[k], "activity_count": len(week_act_ids.get(k, set()))}
                for k in sorted(weeks_map.keys(), reverse=True)
            ]
            if scope == "week" and not selected_week and available_weeks:
                selected_week = available_weeks[0]["key"]

            all_acts = []
            themes_meta = []
            for th in curriculum.get("themes", []):
                themes_meta.append(
                    {"id": th["id"], "title": th["title"], "total": len(th.get("activities", []))}
                )
                for act in th.get("activities", []):
                    all_acts.append(
                        {
                            "id": act["id"],
                            "theme_id": th["id"],
                            "code": act.get("code", ""),
                            "title": act["title"],
                            "short": short_act_label(act),
                            "page": act.get("page"),
                            "type": act["type"],
                            "active": is_activity_active(act, state_map),
                        }
                    )

            if scope == "active":
                columns = [a for a in all_acts if a["active"]]
            elif scope == "week":
                w_aids = week_act_ids.get(selected_week, set())
                columns = [a for a in all_acts if a["id"] in w_aids]
            elif scope == "theme":
                columns = [a for a in all_acts if str(a["theme_id"]) == theme_id_str]
            else:  # summary
                columns = []

            cells = {}
            pc_list = []
            for comp in computers:
                pc_id = comp["pc_no"]
                info = pc_names.get(pc_id, {})
                pc_list.append(
                    {
                        "pc_no": pc_id,
                        "label": comp["label"],
                        "driver_name": info.get("driver_name", ""),
                        "navigator_name": info.get("navigator_name", ""),
                        "class_name": info.get("class_name", class_name),
                    }
                )
                row_cells = {}
                for col in columns:
                    sub = latest_by_pc_act.get((pc_id, col["id"]))
                    if sub:
                        row_cells[col["id"]] = {
                            "score": sub["score"],
                            "passed": bool(sub["passed"]),
                            "attempt_no": sub["attempt_no"],
                            "max_attempts": sub["max_attempts"],
                            "driver_name": sub["driver_name"],
                            "navigator_name": sub["navigator_name"],
                            "class_name": sub["class_name"],
                            "created_at": sub["created_at"],
                            "file_name": sub["file_name"],
                        }
                cells[pc_id] = row_cells

            # Dönem özeti (PC x Tema)
            summary_rows = []
            if scope == "summary":
                acts_by_theme = {}
                for a in all_acts:
                    acts_by_theme.setdefault(a["theme_id"], []).append(a["id"])
                for pc_item in pc_list:
                    pc_id = pc_item["pc_no"]
                    theme_stats = {}
                    total_done = 0
                    total_att = 0
                    sum_scores = 0
                    for th in themes_meta:
                        t_aids = acts_by_theme.get(th["id"], [])
                        t_subs = [latest_by_pc_act[(pc_id, aid)] for aid in t_aids if (pc_id, aid) in latest_by_pc_act]
                        t_done = sum(1 for s in t_subs if s["passed"])
                        t_avg = round(sum(s["score"] for s in t_subs) / len(t_subs)) if t_subs else None
                        theme_stats[str(th["id"])] = {
                            "done": t_done,
                            "attempted": len(t_subs),
                            "total": len(t_aids),
                            "avg": t_avg,
                        }
                        total_done += t_done
                        total_att += len(t_subs)
                        sum_scores += sum(s["score"] for s in t_subs)
                    summary_rows.append(
                        {
                            "pc_no": pc_id,
                            "label": pc_item["label"],
                            "driver_name": pc_item["driver_name"],
                            "navigator_name": pc_item["navigator_name"],
                            "themes": theme_stats,
                            "total_done": total_done,
                            "total_attempted": total_att,
                            "overall_avg": round(sum_scores / total_att) if total_att else None,
                        }
                    )

            return self.send_json(
                {
                    "scope": scope,
                    "class_name": class_name,
                    "selected_week": selected_week,
                    "selected_theme_id": theme_id_str,
                    "available_weeks": available_weeks,
                    "themes": themes_meta,
                    "computers": pc_list,
                    "columns": columns,
                    "cells": cells,
                    "summary_rows": summary_rows,
                }
            )

        if path == "/api/teacher/submission-detail":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            pc_no = (qs.get("pc_no") or [""])[0].strip()
            activity_id = (qs.get("activity_id") or [""])[0].strip()
            curriculum = load_curriculum()
            theme, act = get_activity_by_id(curriculum, activity_id)
            if not act:
                return self.send_json({"error": "Etkinlik bulunamadı"}, HTTPStatus.NOT_FOUND)
            with DB_LOCK:
                conn = get_db()
                sql = "SELECT * FROM submissions WHERE pc_no = ? AND activity_id = ?"
                params = [pc_no, activity_id]
                if class_name:
                    sql += " AND class_name = ?"
                    params.append(class_name)
                sql += " ORDER BY attempt_no ASC, id ASC"
                rows = conn.execute(sql, params).fetchall()
                conn.close()
            attempts = []
            for r in rows:
                attempts.append(
                    {
                        "id": r["id"],
                        "class_name": r["class_name"],
                        "pc_no": r["pc_no"],
                        "driver_name": r["driver_name"],
                        "navigator_name": r["navigator_name"],
                        "attempt_no": r["attempt_no"],
                        "max_attempts": r["max_attempts"],
                        "score": r["score"],
                        "passed": bool(r["passed"]),
                        "answers": json.loads(r["answers_json"]),
                        "feedback": json.loads(r["feedback_json"]),
                        "file_name": r["file_name"],
                        "created_at": r["created_at"],
                    }
                )
            return self.send_json(
                {
                    "theme": {"id": theme["id"], "title": theme["title"]},
                    "activity": act,
                    "attempts": attempts,
                }
            )

        if path == "/api/teacher/pc-history":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            pc_no = (qs.get("pc_no") or [""])[0].strip()
            curriculum = load_curriculum()
            state_map = get_activity_active_map()
            act_info_map = {}
            for th in curriculum.get("themes", []):
                for act in th.get("activities", []):
                    act_info_map[act["id"]] = {
                        "id": act["id"],
                        "theme_id": th["id"],
                        "theme_title": th["title"],
                        "code": act.get("code", ""),
                        "title": act["title"],
                        "page": act.get("page"),
                        "active": is_activity_active(act, state_map),
                    }
            with DB_LOCK:
                conn = get_db()
                if class_name:
                    pc_rows = conn.execute(
                        "SELECT * FROM submissions WHERE class_name = ? AND pc_no = ? ORDER BY id ASC",
                        (class_name, pc_no),
                    ).fetchall()
                    class_act_rows = conn.execute(
                        "SELECT DISTINCT activity_id FROM submissions WHERE class_name = ?",
                        (class_name,),
                    ).fetchall()
                else:
                    pc_rows = conn.execute(
                        "SELECT * FROM submissions WHERE pc_no = ? ORDER BY id ASC",
                        (pc_no,),
                    ).fetchall()
                    class_act_rows = conn.execute(
                        "SELECT DISTINCT activity_id FROM submissions"
                    ).fetchall()
                conn.close()

            latest_by_act = {}
            for r in pc_rows:
                latest_by_act[r["activity_id"]] = dict(r)

            history = []
            for aid, r in latest_by_act.items():
                info = act_info_map.get(aid, {"title": aid, "code": "", "theme_id": "-", "page": "-"})
                wkey, wlabel = week_info_from_ts(r["created_at"])
                history.append(
                    {
                        "activity_id": aid,
                        "theme_id": info.get("theme_id"),
                        "title": f"{info.get('code', '')} {info.get('title', aid)}".strip(),
                        "page": info.get("page"),
                        "class_name": r["class_name"],
                        "driver_name": r["driver_name"],
                        "navigator_name": r["navigator_name"],
                        "attempt_no": r["attempt_no"],
                        "max_attempts": r["max_attempts"],
                        "score": r["score"],
                        "passed": bool(r["passed"]),
                        "file_name": r["file_name"],
                        "created_at": r["created_at"],
                        "week_key": wkey,
                        "week_label": wlabel,
                    }
                )
            history.sort(key=lambda x: x["created_at"], reverse=True)

            # Eksik etkinlikler: bu sınıfta başkalarının yaptığı VEYA şu an aktif olan ama bu PC'nin yapmadığı/geçemediği
            expected_aids = {r["activity_id"] for r in class_act_rows}
            for aid, info in act_info_map.items():
                if info["active"]:
                    expected_aids.add(aid)

            missing = []
            for aid in expected_aids:
                sub = latest_by_act.get(aid)
                if not sub:
                    info = act_info_map.get(aid, {"title": aid, "code": "", "theme_id": "-", "page": "-"})
                    missing.append(
                        {
                            "activity_id": aid,
                            "theme_id": info.get("theme_id"),
                            "title": f"{info.get('code', '')} {info.get('title', aid)}".strip(),
                            "page": info.get("page"),
                            "active": info.get("active", False),
                        }
                    )
            missing.sort(key=lambda x: (str(x["theme_id"]), x["activity_id"]))

            total_att = len(history)
            total_done = sum(1 for h in history if h["passed"])
            avg_score = round(sum(h["score"] for h in history) / total_att) if total_att else 0
            return self.send_json(
                {
                    "pc_no": pc_no,
                    "class_name": class_name,
                    "total_done": total_done,
                    "total_attempted": total_att,
                    "avg_score": avg_score,
                    "history": history,
                    "missing": missing,
                }
            )

        if path == "/api/teacher/export-summary.csv":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            curriculum = load_curriculum()
            computers = get_computers_list()
            with DB_LOCK:
                conn = get_db()
                if class_name:
                    sub_rows = conn.execute(
                        "SELECT * FROM submissions WHERE class_name = ? ORDER BY id ASC",
                        (class_name,),
                    ).fetchall()
                else:
                    sub_rows = conn.execute("SELECT * FROM submissions ORDER BY id ASC").fetchall()
                conn.close()
            latest = {}
            pc_names = {}
            for r in sub_rows:
                latest[(r["pc_no"], r["activity_id"])] = dict(r)
                pc_names[r["pc_no"]] = (r["driver_name"], r["navigator_name"])
            themes = curriculum.get("themes", [])
            buf = io.StringIO()
            buf.write("\ufeff")
            writer = csv.writer(buf, delimiter=";")
            header = ["Bilgisayar", "Etiket", "Son Sürücü", "Son Kılavuz"]
            for th in themes:
                header.append(f"{th['id']}. Tema (Tamam/Top)")
            header.extend(["Toplam Tamamlanan", "Genel Ortalama"])
            writer.writerow(header)
            for comp in computers:
                pc = comp["pc_no"]
                drv, nav = pc_names.get(pc, ("", ""))
                row = [pc, comp["label"], drv, nav]
                t_done_all = 0
                t_att_all = 0
                sum_sc = 0
                for th in themes:
                    aids = [a["id"] for a in th.get("activities", [])]
                    subs = [latest[(pc, aid)] for aid in aids if (pc, aid) in latest]
                    done = sum(1 for s in subs if s["passed"])
                    t_done_all += done
                    t_att_all += len(subs)
                    sum_sc += sum(s["score"] for s in subs)
                    row.append(f"{done}/{len(aids)}")
                avg = round(sum_sc / t_att_all) if t_att_all else 0
                row.extend([t_done_all, avg])
                writer.writerow(row)
            raw = buf.getvalue().encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="bty_5_donem_ozeti.csv"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path == "/api/teacher/submissions":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            activity_id = (qs.get("activity_id") or [""])[0].strip()
            latest_only = (qs.get("latest_only") or ["0"])[0].strip() in ("1", "true")
            search_q = tr_lower((qs.get("search") or [""])[0].strip())
            curriculum = load_curriculum()
            act_map = {
                act["id"]: f"{act.get('code', '')} - {act['title']}"
                for th in curriculum.get("themes", [])
                for act in th.get("activities", [])
            }
            with DB_LOCK:
                conn = get_db()
                sql = "SELECT * FROM submissions WHERE 1=1"
                params = []
                if class_name:
                    sql += " AND class_name = ?"
                    params.append(class_name)
                if activity_id:
                    sql += " AND activity_id = ?"
                    params.append(activity_id)
                sql += " ORDER BY id DESC LIMIT 600"
                rows = conn.execute(sql, params).fetchall()
                conn.close()

            if latest_only:
                seen_keys = set()
                filtered_rows = []
                for r in rows:
                    k = (r["class_name"], r["pc_no"], r["activity_id"])
                    if k not in seen_keys:
                        seen_keys.add(k)
                        filtered_rows.append(r)
                rows = filtered_rows

            items = []
            submitted_pcs = set()
            for r in rows:
                submitted_pcs.add(r["pc_no"])
                act_title = act_map.get(r["activity_id"], r["activity_id"])
                if search_q:
                    hay = tr_lower(f"{r['pc_no']} {r['driver_name']} {r['navigator_name']} {act_title} {r['class_name']}")
                    if search_q not in hay:
                        continue
                items.append(
                    {
                        "id": r["id"],
                        "class_name": r["class_name"],
                        "pc_no": r["pc_no"],
                        "activity_id": r["activity_id"],
                        "activity_title": act_title,
                        "driver_name": r["driver_name"],
                        "navigator_name": r["navigator_name"],
                        "attempt_no": r["attempt_no"],
                        "max_attempts": r["max_attempts"],
                        "score": r["score"],
                        "passed": bool(r["passed"]),
                        "answers": json.loads(r["answers_json"]),
                        "file_name": r["file_name"],
                        "created_at": r["created_at"],
                    }
                )

            missing_pcs = []
            if activity_id:
                for comp in get_computers_list():
                    if comp["pc_no"] not in submitted_pcs:
                        missing_pcs.append({"pc_no": comp["pc_no"], "label": comp["label"]})

            return self.send_json({"submissions": items, "missing_pcs": missing_pcs})

        if path == "/api/teacher/export.csv":
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (qs.get("class_name") or [""])[0].strip()
            curriculum = load_curriculum()
            act_map = {
                act["id"]: f"{act.get('code', '')} {act['title']}"
                for th in curriculum.get("themes", [])
                for act in th.get("activities", [])
            }
            with DB_LOCK:
                conn = get_db()
                if class_name:
                    rows = conn.execute(
                        "SELECT * FROM submissions WHERE class_name = ? ORDER BY class_name, pc_no, activity_id, attempt_no",
                        (class_name,),
                    ).fetchall()
                else:
                    rows = conn.execute(
                        "SELECT * FROM submissions ORDER BY class_name, pc_no, activity_id, attempt_no"
                    ).fetchall()
                conn.close()

            buf = io.StringIO()
            buf.write("\ufeff")  # Excel UTF-8 BOM
            writer = csv.writer(buf, delimiter=";")
            writer.writerow(
                [
                    "Tarih",
                    "Sınıf",
                    "Bilgisayar",
                    "Sürücü",
                    "Kılavuz",
                    "Etkinlik",
                    "Deneme",
                    "Puan",
                    "Durum",
                    "Dosya",
                ]
            )
            for r in rows:
                writer.writerow(
                    [
                        r["created_at"],
                        r["class_name"],
                        r["pc_no"],
                        r["driver_name"],
                        r["navigator_name"],
                        act_map.get(r["activity_id"], r["activity_id"]),
                        f"{r['attempt_no']}/{r['max_attempts']}",
                        r["score"],
                        "Tamamlandı" if r["passed"] else "Devam/Eksik",
                        r["file_name"] or "",
                    ]
                )
            raw = buf.getvalue().encode("utf-8")
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/csv; charset=utf-8")
            self.send_header("Content-Disposition", 'attachment; filename="bty_5_sonuclar.csv"')
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
            return

        if path.startswith("/api/teacher/file/"):
            if not self.is_teacher_authorized(qs):
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            fname = urllib.parse.unquote(path[len("/api/teacher/file/"):])
            safe_name = os.path.basename(fname)
            return self.send_file_response(UPLOADS_DIR / safe_name, download_name=safe_name)

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        body = self.read_json_body()
        if body is None:
            return self.send_json({"error": "Geçersiz JSON verisi"}, HTTPStatus.BAD_REQUEST)

        # Öğrenci ortak oturum
        if path == "/api/student/login":
            client_ip = self.client_address[0]
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            driver_name = (body.get("driver_name") or "").strip()
            navigator_name = (body.get("navigator_name") or "").strip()

            locked_class = get_setting("active_class", "")
            if locked_class:
                if class_name and class_name != locked_class:
                    return self.send_json(
                        {"error": f"Şu anda yalnızca {locked_class} sınıfı giriş yapabilir."},
                        HTTPStatus.FORBIDDEN,
                    )
                class_name = locked_class

            computers = get_computers_list()
            local_ips = set(get_lan_ips()) | {"127.0.0.1", "::1"}
            ip_match = next((c for c in computers if c["ip_address"] and c["ip_address"].strip() == client_ip), None)
            if ip_match:
                pc_no = ip_match["pc_no"]
            elif pc_no:
                chosen = next((c for c in computers if c["pc_no"] == pc_no), None)
                if chosen and chosen["ip_address"] and chosen["ip_address"].strip() != client_ip and client_ip not in local_ips:
                    return self.send_json(
                        {"error": f"{pc_no} ({chosen['label']}) başka bir masaya tanımlı. Kendi bilgisayarınızdan giriş yapınız."},
                        HTTPStatus.FORBIDDEN,
                    )

            if not (class_name and pc_no and driver_name and navigator_name):
                return self.send_json(
                    {"error": "Sınıf, Bilgisayar No, Sürücü ve Kılavuz isimleri zorunludur."},
                    HTTPStatus.BAD_REQUEST,
                )
            with DB_LOCK:
                conn = get_db()
                # IP eşleşmesi olmayan (tanımsız) istemciler için başkasının aktif PC'sine girmeyi engelle;
                # IP'si doğrulanan fiziksel bilgisayar kendi adını düzeltebilir veya oturumuna devam edebilir.
                if not ip_match and client_ip not in local_ips:
                    existing = conn.execute(
                        "SELECT driver_name, navigator_name, updated_at FROM sessions WHERE class_name = ? AND pc_no = ?",
                        (class_name, pc_no),
                    ).fetchone()
                    if existing and is_session_fresh(existing["updated_at"]):
                        same_pair = (
                            tr_lower(existing["driver_name"]) == tr_lower(driver_name)
                            and tr_lower(existing["navigator_name"]) == tr_lower(navigator_name)
                        ) or (
                            tr_lower(existing["driver_name"]) == tr_lower(navigator_name)
                            and tr_lower(existing["navigator_name"]) == tr_lower(driver_name)
                        )
                        if not same_pair:
                            conn.close()
                            return self.send_json(
                                {
                                    "error": (
                                        f"{class_name} - {pc_no} şu anda başka bir grup "
                                        f"({existing['driver_name']} & {existing['navigator_name']}) tarafından kullanılıyor. "
                                        f"Lütfen kendi sınıfınızı ve bilgisayar numaranızı doğru seçiniz."
                                    )
                                },
                                HTTPStatus.CONFLICT,
                            )
                conn.execute(
                    """
                    INSERT INTO sessions (class_name, pc_no, driver_name, navigator_name, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(class_name, pc_no) DO UPDATE SET
                        driver_name = excluded.driver_name,
                        navigator_name = excluded.navigator_name,
                        updated_at = excluded.updated_at
                    """,
                    (class_name, pc_no, driver_name, navigator_name, now_iso()),
                )
                conn.commit()
                conn.close()
            return self.send_json(
                {
                    "ok": True,
                    "session": {
                        "class_name": class_name,
                        "pc_no": pc_no,
                        "driver_name": driver_name,
                        "navigator_name": navigator_name,
                    },
                }
            )

        if path == "/api/student/swap-roles":
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            with DB_LOCK:
                conn = get_db()
                row = conn.execute(
                    "SELECT driver_name, navigator_name FROM sessions WHERE class_name = ? AND pc_no = ?",
                    (class_name, pc_no),
                ).fetchone()
                if not row:
                    conn.close()
                    return self.send_json({"error": "Oturum bulunamadı"}, HTTPStatus.NOT_FOUND)
                new_driver = row["navigator_name"]
                new_nav = row["driver_name"]
                conn.execute(
                    "UPDATE sessions SET driver_name = ?, navigator_name = ?, updated_at = ? WHERE class_name = ? AND pc_no = ?",
                    (new_driver, new_nav, now_iso(), class_name, pc_no),
                )
                conn.commit()
                conn.close()
            return self.send_json(
                {"ok": True, "driver_name": new_driver, "navigator_name": new_nav}
            )

        if path == "/api/student/heartbeat":
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            driver_name = (body.get("driver_name") or "").strip()
            navigator_name = (body.get("navigator_name") or "").strip()
            if not (class_name and pc_no):
                return self.send_json({"ok": False}, HTTPStatus.BAD_REQUEST)
            with DB_LOCK:
                conn = get_db()
                cur = conn.execute(
                    "UPDATE sessions SET updated_at = ? WHERE class_name = ? AND pc_no = ?",
                    (now_iso(), class_name, pc_no),
                )
                if cur.rowcount == 0 and driver_name and navigator_name:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO sessions (class_name, pc_no, driver_name, navigator_name, updated_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (class_name, pc_no, driver_name, navigator_name, now_iso()),
                    )
                conn.commit()
                conn.close()
            return self.send_json({"ok": True})

        if path == "/api/student/logout":
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            if class_name and pc_no:
                with DB_LOCK:
                    conn = get_db()
                    conn.execute(
                        "DELETE FROM sessions WHERE class_name = ? AND pc_no = ?",
                        (class_name, pc_no),
                    )
                    conn.commit()
                    conn.close()
            return self.send_json({"ok": True})

        if path == "/api/student/submit":
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            driver_name = (body.get("driver_name") or "").strip()
            navigator_name = (body.get("navigator_name") or "").strip()
            activity_id = (body.get("activity_id") or "").strip()
            answers = body.get("answers") or {}
            file_payload = body.get("file")

            if not (class_name and pc_no and activity_id):
                return self.send_json({"error": "Eksik bilgi gönderildi."}, HTTPStatus.BAD_REQUEST)

            curriculum = load_curriculum()
            _, act = get_activity_by_id(curriculum, activity_id)
            if not act:
                return self.send_json({"error": "Etkinlik bulunamadı."}, HTTPStatus.NOT_FOUND)

            state_map = get_activity_active_map()
            if not is_activity_active(act, state_map):
                return self.send_json({"error": "Bu etkinlik şu anda öğretmen tarafından kapatılmış."}, HTTPStatus.FORBIDDEN)

            with DB_LOCK:
                conn = get_db()
                prev = conn.execute(
                    """
                    SELECT attempt_no, passed, file_name, driver_name, navigator_name FROM submissions
                    WHERE class_name = ? AND pc_no = ? AND activity_id = ?
                    ORDER BY id DESC LIMIT 1
                    """,
                    (class_name, pc_no, activity_id),
                ).fetchone()
                conn.close()

            prev_attempts = prev["attempt_no"] if prev else 0
            if prev and prev["passed"]:
                return self.send_json(
                    {"error": "Bu etkinliği zaten tam puanla tamamladınız!"},
                    HTTPStatus.BAD_REQUEST,
                )
            if prev_attempts >= MAX_ATTEMPTS:
                return self.send_json(
                    {"error": f"Bu etkinlik için tüm deneme haklarınızı ({MAX_ATTEMPTS}/{MAX_ATTEMPTS}) kullandınız."},
                    HTTPStatus.BAD_REQUEST,
                )

            saved_filename = prev["file_name"] if prev else None
            if file_payload and file_payload.get("data_base64"):
                raw_name = os.path.basename(file_payload.get("name") or "dosya")
                raw_name = re.sub(r"[^a-zA-Z0-9._-]", "_", raw_name)
                try:
                    file_bytes = base64.b64decode(file_payload["data_base64"])
                except Exception:
                    return self.send_json({"error": "Dosya verisi çözümlenemedi."}, HTTPStatus.BAD_REQUEST)
                if len(file_bytes) > MAX_UPLOAD_BYTES:
                    return self.send_json({"error": "Dosya boyutu 15 MB sınırını aşıyor."}, HTTPStatus.BAD_REQUEST)
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                safe_cls = re.sub(r"[^a-zA-Z0-9]", "", class_name)
                saved_filename = f"{safe_cls}_{pc_no}_{activity_id}_{ts}_{raw_name}"
                (UPLOADS_DIR / saved_filename).write_bytes(file_bytes)

            attempt_no = prev_attempts + 1
            result = grade_activity(act, answers, attempt_no, MAX_ATTEMPTS, saved_filename)

            with DB_LOCK:
                conn = get_db()
                conn.execute(
                    """
                    INSERT INTO submissions
                    (class_name, pc_no, activity_id, driver_name, navigator_name,
                     attempt_no, max_attempts, score, max_score, passed,
                     answers_json, feedback_json, file_name, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        class_name,
                        pc_no,
                        activity_id,
                        driver_name,
                        navigator_name,
                        attempt_no,
                        MAX_ATTEMPTS,
                        result["score"],
                        result["max_score"],
                        1 if result["passed"] else 0,
                        json.dumps(answers, ensure_ascii=False),
                        json.dumps(result, ensure_ascii=False),
                        saved_filename,
                        now_iso(),
                    ),
                )
                conn.execute(
                    "UPDATE sessions SET updated_at = ? WHERE class_name = ? AND pc_no = ?",
                    (now_iso(), class_name, pc_no),
                )
                conn.commit()
                conn.close()

            result["file_name"] = saved_filename
            return self.send_json(result)

        # Öğretmen girişi
        if path == "/api/teacher/login":
            pin = str(body.get("pin") or "").strip()
            if pin != TEACHER_PIN:
                return self.send_json({"error": "Erişim kodu hatalı."}, HTTPStatus.UNAUTHORIZED)
            token = secrets.token_hex(24)
            TEACHER_TOKENS.add(token)
            return self.send_json({"ok": True, "token": token})

        # Yetkili öğretmen işlemleri
        if path == "/api/teacher/toggle-activity":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            active = 1 if body.get("active") else 0
            activity_id = body.get("activity_id")
            theme_id = body.get("theme_id")
            curriculum = load_curriculum()
            target_ids = []
            if activity_id:
                target_ids = [activity_id]
            elif theme_id is not None:
                for th in curriculum.get("themes", []):
                    if str(th["id"]) == str(theme_id):
                        target_ids = [a["id"] for a in th.get("activities", [])]
                        break
            with DB_LOCK:
                conn = get_db()
                for aid in target_ids:
                    conn.execute(
                        """
                        INSERT INTO activity_state (activity_id, active) VALUES (?, ?)
                        ON CONFLICT(activity_id) DO UPDATE SET active = excluded.active
                        """,
                        (aid, active),
                    )
                conn.commit()
                conn.close()
            return self.send_json({"ok": True, "updated": len(target_ids)})

        if path == "/api/teacher/classes":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            action = body.get("action")
            name = (body.get("name") or "").strip()
            if not name:
                return self.send_json({"error": "Sınıf adı boş olamaz."}, HTTPStatus.BAD_REQUEST)
            with DB_LOCK:
                conn = get_db()
                if action == "add":
                    conn.execute("INSERT OR IGNORE INTO classes (name) VALUES (?)", (name,))
                elif action == "delete":
                    conn.execute("DELETE FROM classes WHERE name = ?", (name,))
                conn.commit()
                classes = [r["name"] for r in conn.execute("SELECT name FROM classes ORDER BY name").fetchall()]
                conn.close()
            return self.send_json({"ok": True, "classes": classes})

        if path == "/api/teacher/clear-sessions":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            with DB_LOCK:
                conn = get_db()
                if pc_no and class_name:
                    conn.execute("DELETE FROM sessions WHERE class_name = ? AND pc_no = ?", (class_name, pc_no))
                elif pc_no:
                    conn.execute("DELETE FROM sessions WHERE pc_no = ?", (pc_no,))
                elif class_name:
                    conn.execute("DELETE FROM sessions WHERE class_name = ?", (class_name,))
                else:
                    conn.execute("DELETE FROM sessions")
                conn.commit()
                conn.close()
            return self.send_json({"ok": True})

        if path == "/api/teacher/computers":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            action = (body.get("action") or "").strip()
            pc_no = (body.get("pc_no") or "").strip().upper()
            label = (body.get("label") or "").strip()
            ip_address = (body.get("ip_address") or "").strip()
            if not pc_no:
                return self.send_json({"error": "Bilgisayar kodu (örn: PC-19) zorunludur."}, HTTPStatus.BAD_REQUEST)
            with DB_LOCK:
                conn = get_db()
                if action == "upsert":
                    if not label:
                        label = pc_no
                    conn.execute(
                        """
                        INSERT INTO computers (pc_no, label, ip_address) VALUES (?, ?, ?)
                        ON CONFLICT(pc_no) DO UPDATE SET
                            label = excluded.label,
                            ip_address = excluded.ip_address
                        """,
                        (pc_no, label, ip_address),
                    )
                elif action == "delete":
                    conn.execute("DELETE FROM computers WHERE pc_no = ?", (pc_no,))
                conn.commit()
                computers = [dict(r) for r in conn.execute("SELECT pc_no, label, ip_address FROM computers ORDER BY pc_no").fetchall()]
                conn.close()
            return self.send_json({"ok": True, "computers": computers})

        if path == "/api/teacher/settings":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            active_class = (body.get("active_class") or "").strip()
            with DB_LOCK:
                conn = get_db()
                conn.execute(
                    """
                    INSERT INTO settings (key, value) VALUES ('active_class', ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    (active_class,),
                )
                conn.commit()
                conn.close()
            return self.send_json({"ok": True, "active_class": active_class})

        if path == "/api/teacher/preview-grade":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            activity_id = (body.get("activity_id") or "").strip()
            answers = body.get("answers") or {}
            uploaded_file = body.get("file_name") or None
            reveal = bool(body.get("reveal_answers", True))
            curriculum = load_curriculum()
            _, act = get_activity_by_id(curriculum, activity_id)
            if not act:
                return self.send_json({"error": "Etkinlik bulunamadı"}, HTTPStatus.NOT_FOUND)
            attempt_no = MAX_ATTEMPTS if reveal else 1
            result = grade_activity(act, answers, attempt_no, MAX_ATTEMPTS, uploaded_file)
            result["sandbox"] = True
            return self.send_json(result)

        if path == "/api/teacher/activity/save":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            activity_id = (body.get("activity_id") or "").strip()
            updated = body.get("activity")
            if not activity_id or not isinstance(updated, dict):
                return self.send_json({"error": "Geçersiz etkinlik verisi"}, HTTPStatus.BAD_REQUEST)
            if not (updated.get("title") or "").strip():
                return self.send_json({"error": "Etkinlik başlığı boş olamaz"}, HTTPStatus.BAD_REQUEST)

            with DB_LOCK:
                curriculum = load_curriculum()
                found = False
                for th in curriculum.get("themes", []):
                    for idx, act in enumerate(th.get("activities", [])):
                        if act["id"] == activity_id:
                            merged = dict(act)
                            for k in ("title", "code", "page", "instructions", "options", "items", "steps", "shuffled_steps", "correct_order", "checklist", "require_file", "allowed_extensions", "prompts", "allow_file"):
                                if k in updated:
                                    merged[k] = updated[k]
                            th["activities"][idx] = merged
                            found = True
                            saved_act = merged
                            break
                    if found:
                        break
                if not found:
                    return self.send_json({"error": "Etkinlik bulunamadı"}, HTTPStatus.NOT_FOUND)
                save_curriculum(curriculum)
            return self.send_json({"ok": True, "activity": saved_act})

        if path == "/api/teacher/reset-attempts":
            if not self.is_teacher_authorized():
                return self.send_json({"error": "Yetkisiz erişim"}, HTTPStatus.UNAUTHORIZED)
            class_name = (body.get("class_name") or "").strip()
            pc_no = (body.get("pc_no") or "").strip()
            activity_id = (body.get("activity_id") or "").strip()
            if not (pc_no and activity_id):
                return self.send_json({"error": "Bilgisayar ve etkinlik seçimi zorunludur."}, HTTPStatus.BAD_REQUEST)
            with DB_LOCK:
                conn = get_db()
                if class_name:
                    cur = conn.execute(
                        "DELETE FROM submissions WHERE class_name = ? AND pc_no = ? AND activity_id = ?",
                        (class_name, pc_no, activity_id),
                    )
                else:
                    cur = conn.execute(
                        "DELETE FROM submissions WHERE pc_no = ? AND activity_id = ?",
                        (pc_no, activity_id),
                    )
                deleted = cur.rowcount
                conn.commit()
                conn.close()
            return self.send_json({"ok": True, "deleted": deleted})

        self.send_error(HTTPStatus.NOT_FOUND)


def main():
    port = DEFAULT_PORT
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass

    init_db()
    server = ThreadingHTTPServer(("0.0.0.0", port), PortalHandler)
    ips = get_lan_ips()

    print("=" * 64)
    print("  5. SINIF BTY YEREL AĞ (LAN) ETKİNLİK PORTALI BAŞLATILDI")
    print("=" * 64)
    print(f"  Öğrenci Adresi (Yerel): http://localhost:{port}")
    for ip in ips:
        print(f"  Öğrenci Adresi (LAN)  : http://{ip}:{port}")
    print("-" * 64)
    print(f"  Öğretmen Paneli       : http://localhost:{port}/ogretmen")
    for ip in ips:
        print(f"  Öğretmen Paneli (LAN) : http://{ip}:{port}/ogretmen")
    print(f"  Öğretmen Erişim Kodu  : {TEACHER_PIN}")
    print("=" * 64)
    print("  Durdurmak için Ctrl+C tuşlarına basınız.\n")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nSunucu kapatıldı.")
        server.server_close()


if __name__ == "__main__":
    main()
