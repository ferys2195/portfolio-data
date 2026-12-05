#!/usr/bin/env python3
"""Audit GitHub repositories against the bilingual portfolio data.

Commands
--------
inventory : list every GitHub repository and compare it with projects.json.
validate  : validate the three portfolio JSON files for structural parity.

Only the Python standard library is used. The inventory command requires the
GitHub CLI (`gh`) to be authenticated, or a cached repository JSON file passed
with --repos-json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

SKILL_DIR = Path(__file__).resolve().parent.parent
DEFAULT_MAP = SKILL_DIR / "references" / "repo-map.json"
DEFAULT_OWNER = "ferys2195"

REPO_FIELDS = (
    "name,isPrivate,isFork,isArchived,description,homepageUrl,"
    "pushedAt,createdAt,url,primaryLanguage,repositoryTopics"
)

REQUIRED_FIELDS = (
    "id",
    "name",
    "projectType",
    "image",
    "category",
    "organization",
    "period",
    "description",
    "highlights",
    "tech",
    "links",
    "is_pin",
    "sort_order",
)

CATEGORY_PAIRS = (
    ("Pemerintahan", "Government"),
    ("GIS & Pemetaan", "GIS & Mapping"),
    ("Keuangan", "Finance"),
    ("Pendidikan", "Education"),
    ("Website Korporat", "Corporate Website"),
    ("Pembelajaran Bahasa", "Language Learning"),
    ("Karir", "Career"),
    ("Permainan", "Game"),
    ("Portfolio", "Portfolio"),
)
ID_TO_EN = dict(CATEGORY_PAIRS)
EN_TO_ID = {en: id_ for id_, en in CATEGORY_PAIRS}

IMAGE_PREFIX = "https://ik.imagekit.io/mafhi/portfolio/"
SOURCE_PREFIX = "https://github.com/"


def configure_stdout() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except (AttributeError, OSError):
        pass


def read_json(path: Path):
    data = Path(path).read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16")
    else:
        text = data.decode("utf-8-sig")
    return json.loads(text)


def find_root(explicit: str | None) -> Path:
    if explicit:
        root = Path(explicit).resolve()
        if not (root / "projects.json").is_file():
            raise SystemExit(f"Bukan root portfolio-data: {root}")
        return root

    start = Path.cwd().resolve()
    for candidate in (start, *start.parents):
        if (candidate / "projects.json").is_file() and (
            candidate / "lang" / "en" / "projects.json"
        ).is_file():
            return candidate
    raise SystemExit(
        "Tidak menemukan root portfolio-data. Jalankan dari repository atau "
        "gunakan --root."
    )


def run_gh(args: list[str]) -> str:
    try:
        completed = subprocess.run(
            ["gh", *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except FileNotFoundError:
        raise SystemExit(
            "GitHub CLI (gh) tidak ditemukan. Install gh dan jalankan "
            "`gh auth login`, atau gunakan --repos-json."
        ) from None

    if completed.returncode != 0:
        raise SystemExit(
            f"`gh {' '.join(args)}` gagal:\n{completed.stderr.strip()}"
        )
    return completed.stdout


def normalize_url(url: str | None) -> str:
    """Return a comparable host+path form for a URL."""
    if not url:
        return ""
    value = url.strip()
    if not value:
        return ""
    if "://" not in value:
        value = "https://" + value

    parts = urlsplit(value)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    if ":" in host and host.rsplit(":", 1)[1] in {"80", "443"}:
        host = host.rsplit(":", 1)[0]
    path = parts.path.rstrip("/")
    return host + path


def github_repo_name(url: str | None, owner: str) -> str | None:
    if not url:
        return None
    match = re.search(
        rf"github\.com/{re.escape(owner)}/([^/?#]+)", url, flags=re.IGNORECASE
    )
    return match.group(1).lower() if match else None


def load_repos(args) -> list[dict]:
    if args.repos_json:
        data = read_json(Path(args.repos_json))
    else:
        output = run_gh(
            [
                "repo",
                "list",
                args.owner,
                "--limit",
                "400",
                "--json",
                REPO_FIELDS,
            ]
        )
        data = json.loads(output)

    if not isinstance(data, list):
        raise SystemExit("Format daftar repository tidak valid (harus array).")
    return data


def load_projects(root: Path) -> tuple[list[dict], list[dict], dict]:
    root_doc = read_json(root / "projects.json")
    en_doc = read_json(root / "lang" / "en" / "projects.json")
    id_doc = read_json(root / "lang" / "id" / "projects.json")
    return root_doc["projects"], en_doc["projects"], id_doc


def build_context(projects: list[dict], map_doc: dict, owner: str):
    repo_map = {
        str(key).lower(): value
        for key, value in (map_doc.get("repos") or {}).items()
    }

    url_to_ids: dict[str, set[int]] = {}
    source_repo_ids: dict[str, set[int]] = {}
    for project in projects:
        links = project.get("links") or {}
        for key in ("demo", "source"):
            normalized = normalize_url(links.get(key))
            if normalized:
                url_to_ids.setdefault(normalized, set()).add(project["id"])

        source_repo = github_repo_name(links.get("source"), owner)
        if source_repo:
            source_repo_ids.setdefault(source_repo, set()).add(project["id"])

    return repo_map, url_to_ids, source_repo_ids


def classify_repo(repo: dict, repo_map: dict, url_to_ids: dict, source_repo_ids):
    name = repo["name"].lower()
    entry = repo_map.get(name) or {}
    status = entry.get("status")
    ids = entry.get("projects") or []
    note = entry.get("note") or entry.get("reason") or ""

    if status == "excluded":
        return {
            "bucket": "EXCLUDED",
            "ids": [],
            "basis": "repo-map",
            "reason": note or "Dikecualikan.",
        }

    if status == "confirmed":
        return {
            "bucket": "MAPPED",
            "ids": ids,
            "basis": "repo-map",
            "reason": note,
        }

    if status == "related":
        return {
            "bucket": "MAPPED",
            "ids": ids,
            "basis": "repo pendukung",
            "reason": note,
        }

    if status == "unconfirmed":
        return {
            "bucket": "NEEDS_REVIEW",
            "ids": ids,
            "basis": "repo-map (belum dikonfirmasi)",
            "reason": note or "Pemetaan perlu dikonfirmasi.",
        }

    if repo.get("isFork"):
        return {
            "bucket": "EXCLUDED",
            "ids": [],
            "basis": "otomatis",
            "reason": "Fork proyek pihak lain.",
        }

    if repo.get("isArchived"):
        return {
            "bucket": "EXCLUDED",
            "ids": [],
            "basis": "otomatis",
            "reason": "Repository diarsipkan.",
        }

    auto_ids = set(source_repo_ids.get(name, set()))
    auto_ids.update(url_to_ids.get(normalize_url(repo.get("homepageUrl")), set()))
    if auto_ids:
        return {
            "bucket": "MAPPED",
            "ids": sorted(auto_ids),
            "basis": "URL match",
            "reason": "Cocok dengan links.source atau links.demo.",
        }

    return {
        "bucket": "CANDIDATE",
        "ids": [],
        "basis": "belum terpetakan",
        "reason": note,
    }


def md_escape(value) -> str:
    if value is None:
        return ""
    return str(value).replace("|", "\\|").replace("\n", " ").strip()


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return "_Tidak ada._\n"
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(md_escape(cell) for cell in row) + " |")
    return "\n".join(lines) + "\n"


def short_date(value: str | None) -> str:
    return value[:10] if value else ""


def visibility(repo: dict) -> str:
    return "private" if repo.get("isPrivate") else "public"


def build_report(
    root: Path,
    owner: str,
    repos: list[dict],
    projects: list[dict],
    rows: list[dict],
    map_doc: dict,
) -> str:
    id_to_name = {project["id"]: project["name"] for project in projects}
    repo_by_name = {repo["name"].lower(): repo for repo in repos}

    buckets: dict[str, list[dict]] = {
        "MAPPED": [],
        "NEEDS_REVIEW": [],
        "CANDIDATE": [],
        "EXCLUDED": [],
    }
    for row in rows:
        buckets[row["bucket"]].append(row)

    for bucket in buckets.values():
        bucket.sort(key=lambda item: item["repo"].get("pushedAt") or "", reverse=True)

    confirmed_ids: set[int] = set()
    all_mapped_ids: set[int] = set()
    for row in rows:
        if row["bucket"] in {"MAPPED", "NEEDS_REVIEW"}:
            all_mapped_ids.update(row["ids"])
        if row["bucket"] == "MAPPED":
            confirmed_ids.update(row["ids"])

    no_repo_projects = [
        project
        for project in projects
        if project["id"] not in confirmed_ids
    ]

    map_missing = [
        name
        for name, entry in (map_doc.get("repos") or {}).items()
        if name.lower() not in repo_by_name
    ]

    private_sources = []
    missing_sources = []
    archived_sources = []
    demo_notes = []
    for project in projects:
        links = project.get("links") or {}
        source = links.get("source")
        source_repo = github_repo_name(source, owner)
        if source and not source_repo:
            missing_sources.append(
                (project["id"], project["name"], source, "URL bukan repo milik owner")
            )
        elif source_repo:
            repo = repo_by_name.get(source_repo)
            if repo is None:
                missing_sources.append(
                    (project["id"], project["name"], source, "Repo tidak ditemukan")
                )
            elif repo.get("isPrivate"):
                private_sources.append(
                    (project["id"], project["name"], repo["name"])
                )
            elif repo.get("isArchived"):
                archived_sources.append(
                    (project["id"], project["name"], repo["name"])
                )

        demo = links.get("demo")
        mapped_repos = [
            row["repo"]
            for row in rows
            if row["bucket"] == "MAPPED" and project["id"] in row["ids"]
        ]
        homepage = next(
            (repo.get("homepageUrl") for repo in mapped_repos if repo.get("homepageUrl")),
            None,
        )
        if demo and homepage and normalize_url(demo) != normalize_url(homepage):
            demo_notes.append(
                (project["id"], project["name"], demo, homepage)
            )

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    lines = [
        "# Audit Repository Portfolio",
        "",
        f"- Waktu: {now}",
        f"- Owner GitHub: `{owner}`",
        f"- Total repository: {len(repos)} "
        f"(public {sum(1 for r in repos if not r.get('isPrivate'))}, "
        f"private {sum(1 for r in repos if r.get('isPrivate'))})",
        f"- Total project portfolio: {len(projects)}",
        "",
        "## Ringkasan",
        "",
        md_table(
            ["Status", "Jumlah"],
            [
                ["Sudah tercakup (MAPPED)", str(len(buckets["MAPPED"]))],
                ["Perlu ditinjau (NEEDS_REVIEW)", str(len(buckets["NEEDS_REVIEW"]))],
                ["Kandidat baru (CANDIDATE)", str(len(buckets["CANDIDATE"]))],
                ["Dikecualikan (EXCLUDED)", str(len(buckets["EXCLUDED"]))],
            ],
        ),
        "",
        "## Sudah tercakup",
        "",
        md_table(
            ["Repository", "Visibilitas", "Project", "Dasar"],
            [
                [
                    row["repo"]["name"],
                    visibility(row["repo"]),
                    ", ".join(
                        f"{pid} - {id_to_name.get(pid, '?')}" for pid in row["ids"]
                    ),
                    row["basis"],
                ]
                for row in buckets["MAPPED"]
            ],
        ),
        "",
        "## Perlu ditinjau",
        "",
        md_table(
            ["Repository", "Visibilitas", "Project terkait", "Alasan"],
            [
                [
                    row["repo"]["name"],
                    visibility(row["repo"]),
                    ", ".join(str(pid) for pid in row["ids"]) or "-",
                    row["reason"],
                ]
                for row in buckets["NEEDS_REVIEW"]
            ],
        ),
        "",
        "## Kandidat baru",
        "",
        md_table(
            ["Repository", "Visibilitas", "Bahasa", "Terakhir push", "Homepage", "Deskripsi"],
            [
                [
                    row["repo"]["name"],
                    visibility(row["repo"]),
                    (row["repo"].get("primaryLanguage") or {}).get("name", ""),
                    short_date(row["repo"].get("pushedAt")),
                    row["repo"].get("homepageUrl") or "",
                    row["repo"].get("description") or "",
                ]
                for row in buckets["CANDIDATE"]
            ],
        ),
        "",
        "## Dikecualikan",
        "",
        md_table(
            ["Repository", "Alasan"],
            [
                [row["repo"]["name"], row["reason"]]
                for row in buckets["EXCLUDED"]
            ],
        ),
        "",
        "## Drift & peringatan",
        "",
    ]

    warnings = []
    for pid, name, repo_name in private_sources:
        warnings.append(
            f"- **Source privat**: project {pid} ({name}) memasang "
            f"`links.source` ke repo privat `{repo_name}`. Hapus `source`."
        )
    for pid, name, url, reason in missing_sources:
        warnings.append(
            f"- **Source tidak valid**: project {pid} ({name}) -> {url} ({reason})."
        )
    for pid, name, repo_name in archived_sources:
        warnings.append(
            f"- **Source diarsipkan**: project {pid} ({name}) -> `{repo_name}`."
        )
    for name in map_missing:
        warnings.append(
            f"- **Repo-map usang**: `{name}` tidak ada lagi di GitHub. "
            "Perbarui `references/repo-map.json`."
        )
    for pid, name, demo, homepage in demo_notes:
        warnings.append(
            f"- **Demo berbeda dari homepage repo**: project {pid} ({name}) "
            f"demo `{demo}` vs homepage `{homepage}`. Pastikan keduanya kanal resmi."
        )

    lines.append("\n".join(warnings) if warnings else "_Tidak ada peringatan._")
    lines.extend(["", "## Project tanpa repository terkonfirmasi", ""])

    hint = map_doc.get("projectHints") or {}
    lines.append(
        md_table(
            ["ID", "Project", "Catatan"],
            [
                [str(project["id"]), project["name"], hint.get(str(project["id"]), "")]
                for project in no_repo_projects
            ],
        )
    )

    lines.extend(
        [
            "",
            "## Langkah berikutnya",
            "",
            "1. Konfirmasi setiap item **Perlu ditinjau** dan **Kandidat baru**.",
            "2. Untuk kandidat yang layak, inspeksi README dan manifest sebelum "
            "menyusun entri (lihat `references/entry-template.md`).",
            "3. Perbarui `references/repo-map.json` dengan keputusan baru, lalu isi "
            "`lastAudit`.",
            "4. Tulis entri ke tiga file JSON hanya setelah pengguna menyetujui.",
            "5. Jalankan `validate` sebelum commit.",
            "",
        ]
    )
    return "\n".join(lines)


def command_inventory(args) -> int:
    root = find_root(args.root)
    map_path = Path(args.map) if args.map else DEFAULT_MAP
    map_doc = read_json(map_path)
    projects, _, _ = load_projects(root)
    repos = load_repos(args)

    repo_map, url_to_ids, source_repo_ids = build_context(
        projects, map_doc, args.owner
    )

    rows = []
    for repo in repos:
        decision = classify_repo(repo, repo_map, url_to_ids, source_repo_ids)
        rows.append({"repo": repo, **decision})

    report = build_report(root, args.owner, repos, projects, rows, map_doc)

    if args.out == "-":
        print(report)
        return 0

    out_path = Path(args.out) if args.out else (
        root / "reports" / f"repo-audit-{datetime.now():%Y%m%d-%H%M%S}.md"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")

    counts = {key: 0 for key in ("MAPPED", "NEEDS_REVIEW", "CANDIDATE", "EXCLUDED")}
    for row in rows:
        counts[row["bucket"]] += 1

    if args.json_out:
        json_path = Path(args.json_out)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(
            json.dumps(
                {
                    "generatedAt": datetime.now().isoformat(timespec="seconds"),
                    "owner": args.owner,
                    "counts": counts,
                    "rows": [
                        {
                            "name": row["repo"]["name"],
                            "private": bool(row["repo"].get("isPrivate")),
                            "fork": bool(row["repo"].get("isFork")),
                            "archived": bool(row["repo"].get("isArchived")),
                            "bucket": row["bucket"],
                            "projectIds": row["ids"],
                            "basis": row["basis"],
                            "reason": row["reason"],
                            "homepageUrl": row["repo"].get("homepageUrl"),
                            "pushedAt": row["repo"].get("pushedAt"),
                        }
                        for row in rows
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )

    print("Audit selesai.")
    for key in ("MAPPED", "NEEDS_REVIEW", "CANDIDATE", "EXCLUDED"):
        print(f"- {key}: {counts[key]}")
    print(f"Laporan: {out_path}")
    return 0


def validate_document(root: Path, check_links: bool, owner: str) -> int:
    errors: list[str] = []
    warnings: list[str] = []

    try:
        root_doc = read_json(root / "projects.json")
        en_doc = read_json(root / "lang" / "en" / "projects.json")
        id_doc = read_json(root / "lang" / "id" / "projects.json")
    except json.JSONDecodeError as exc:
        print(f"JSON tidak valid: {exc}")
        return 2

    root_projects = root_doc.get("projects")
    en_projects = en_doc.get("projects")
    id_projects = id_doc.get("projects")

    if not isinstance(root_projects, list) or not isinstance(en_projects, list):
        errors.append("projects.json dan lang/en/projects.json harus punya array projects.")
        root_projects = root_projects or []
        en_projects = en_projects or []
        id_projects = id_projects or []
    if not isinstance(id_projects, list):
        errors.append("lang/id/projects.json harus punya array projects.")
        id_projects = []

    if root_doc != en_doc:
        errors.append("projects.json (root) tidak identik dengan lang/en/projects.json.")

    en_ids = [project.get("id") for project in en_projects]
    id_ids = [project.get("id") for project in id_projects]
    if en_ids != id_ids:
        errors.append("Urutan/daftar id lang/id dan lang/en tidak sama.")
    if len(set(en_ids)) != len(en_ids):
        errors.append("Ada id duplikat di lang/en/projects.json.")
    if len(set(id_ids)) != len(id_ids):
        errors.append("Ada id duplikat di lang/id/projects.json.")

    id_by_id = {project.get("id"): project for project in id_projects}
    private_check: dict[str, bool] = {}

    for project in en_projects:
        pid = project.get("id")
        label = f"project {pid} ({project.get('name', '?')})"

        for field in REQUIRED_FIELDS:
            if field not in project:
                warnings.append(
                    f"{label}: field '{field}' belum ada (wajib untuk entri baru)."
                )

        if not isinstance(pid, int):
            errors.append(f"{label}: id harus integer.")
        if not isinstance(project.get("name"), str) or not project.get("name", "").strip():
            errors.append(f"{label}: name harus string non-kosong.")

        project_type = project.get("projectType")
        if project_type is not None and project_type not in {"personal", "client"}:
            errors.append(f"{label}: projectType harus 'personal' atau 'client'.")
        if "is_pin" in project and not isinstance(project.get("is_pin"), bool):
            errors.append(f"{label}: is_pin harus boolean.")
        if "sort_order" in project and not isinstance(project.get("sort_order"), int):
            errors.append(f"{label}: sort_order harus integer.")
        if "period" in project and (
            not isinstance(project.get("period"), str)
            or not project.get("period", "").strip()
        ):
            errors.append(f"{label}: period harus string non-kosong.")
        if "description" in project and (
            not isinstance(project.get("description"), str)
            or not project.get("description", "").strip()
        ):
            errors.append(f"{label}: description harus string non-kosong.")

        image = project.get("image")
        if image is not None and (
            not isinstance(image, str) or not image.startswith(IMAGE_PREFIX)
        ):
            warnings.append(f"{label}: image tidak memakai prefix ImageKit standar.")

        highlights = project.get("highlights")
        if highlights is not None:
            if not isinstance(highlights, list) or not all(
                isinstance(item, str) and item.strip() for item in highlights
            ):
                errors.append(f"{label}: highlights harus array string tidak kosong.")
            elif not 3 <= len(highlights) <= 4:
                warnings.append(
                    f"{label}: highlights berisi {len(highlights)} poin (disarankan 3-4)."
                )

        tech = project.get("tech")
        if tech is not None:
            if not isinstance(tech, list) or not tech or not all(
                isinstance(item, str) and item.strip() for item in tech
            ):
                errors.append(f"{label}: tech harus array string tidak kosong.")

        links = project.get("links")
        if links is not None and not isinstance(links, dict):
            errors.append(f"{label}: links harus object.")
        elif isinstance(links, dict):
            unknown = set(links) - {"demo", "source"}
            if unknown:
                warnings.append(f"{label}: key links tidak dikenal: {sorted(unknown)}.")
            for key, value in links.items():
                if not isinstance(value, str) or not value.startswith(("http://", "https://")):
                    errors.append(f"{label}: links.{key} harus URL http(s).")
            source = links.get("source")
            if source and not source.startswith(SOURCE_PREFIX):
                warnings.append(f"{label}: links.source bukan URL GitHub.")

        organization = project.get("organization", "")
        if project.get("projectType") == "personal" and organization:
            warnings.append(
                f"{label}: projectType personal tetapi organization terisi "
                f"('{organization}')."
            )
        if project.get("projectType") == "client" and not organization:
            warnings.append(f"{label}: projectType client tetapi organization kosong.")

        en_category = project.get("category")
        if en_category not in EN_TO_ID:
            errors.append(f"{label}: kategori EN tidak dikenal: {en_category!r}.")

        id_project = id_by_id.get(pid)
        if id_project:
            if id_project.get("name") != project.get("name"):
                warnings.append(f"{label}: name ID dan EN berbeda.")
            id_category = id_project.get("category")
            if id_category not in ID_TO_EN:
                errors.append(f"{label}: kategori ID tidak dikenal: {id_category!r}.")
            elif en_category in EN_TO_ID and ID_TO_EN[id_category] != en_category:
                errors.append(
                    f"{label}: kategori ID/EN tidak berpasangan "
                    f"({id_category!r} vs {en_category!r})."
                )

        source = (project.get("links") or {}).get("source")
        repo_name = github_repo_name(source, owner)
        if repo_name and check_links:
            if repo_name not in private_check:
                try:
                    output = run_gh(
                        ["api", f"repos/{owner}/{repo_name}", "--jq", ".private"]
                    )
                    private_check[repo_name] = output.strip().lower() == "true"
                except SystemExit:
                    warnings.append(
                        f"{label}: gagal memeriksa visibilitas repo '{repo_name}'."
                    )
                    private_check[repo_name] = False
            if private_check[repo_name]:
                errors.append(
                    f"{label}: links.source menunjuk repo privat '{repo_name}'."
                )

    print(f"Project diperiksa: {len(en_projects)}")
    if errors:
        print(f"\nERROR ({len(errors)}):")
        for item in errors:
            print(f"- {item}")
    if warnings:
        print(f"\nPERINGATAN ({len(warnings)}):")
        for item in warnings:
            print(f"- {item}")
    if not errors and not warnings:
        print("Semua file valid dan konsisten.")

    return 2 if errors else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audit_repos",
        description="Audit repository GitHub terhadap data portfolio bilingual.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    inventory = subparsers.add_parser(
        "inventory", help="Buat laporan cakupan repository."
    )
    inventory.add_argument("--root", help="Root repository portfolio-data.")
    inventory.add_argument("--owner", default=DEFAULT_OWNER, help="Owner GitHub.")
    inventory.add_argument("--map", help="Path repo-map.json alternatif.")
    inventory.add_argument(
        "--repos-json",
        help="Pakai file JSON hasil `gh repo list --json ...` (offline).",
    )
    inventory.add_argument(
        "--out",
        help="Path laporan markdown, atau '-' untuk stdout. Default: reports/.",
    )
    inventory.add_argument("--json-out", help="Tulis ringkasan mesin dalam JSON.")
    inventory.set_defaults(func=command_inventory)

    validate = subparsers.add_parser(
        "validate", help="Validasi tiga file projects JSON."
    )
    validate.add_argument("--root", help="Root repository portfolio-data.")
    validate.add_argument("--owner", default=DEFAULT_OWNER, help="Owner GitHub.")
    validate.add_argument(
        "--check-links",
        action="store_true",
        help="Periksa visibilitas repo pada links.source via gh.",
    )
    validate.set_defaults(func=lambda args: validate_document(
        find_root(args.root), args.check_links, args.owner
    ))

    return parser


def main() -> int:
    configure_stdout()
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
