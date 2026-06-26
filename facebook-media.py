#!/usr/bin/env python3
"""Extrait les médias (photos, vidéos, audios) depuis un export Facebook.

Script simple, sans dépendances, réutilisable et non personnel.
Ignore les fichiers .json, .html, et métadonnées.
Copie les vrais médias, avec tri optionnel par année.

Usage de base :
  python3 facebook-media.py ~/chemin/vers/export-facebook -o ~/facebook-media
  python3 facebook-media.py export-facebook --by-year -o ~/fb-medias
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any

# Extensions considérées comme médias
MEDIA_EXTS: set[str] = {
    # Images
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".heic", ".heif",
    ".raw", ".dng", ".tiff", ".tif", ".bmp", ".avif",
    # Vidéos
    ".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v", ".3gp",
    ".mpg", ".mpeg", ".ts", ".mts", ".m2ts", ".wmv",
    # Audio
    ".mp3", ".m4a", ".aac", ".wav", ".flac", ".ogg", ".opus", ".wma",
}

ALWAYS_EXCLUDE: set[str] = {".json", ".html", ".htm"}


def human_size(n: int) -> str:
    for unit in ("o", "Ko", "Mo", "Go", "To"):
        if n < 1024:
            return f"{n:.0f} {unit}" if unit == "o" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} Po"


def is_media_file(p: Path) -> bool:
    ext = p.suffix.lower()
    if ext in ALWAYS_EXCLUDE:
        return False
    return ext in MEDIA_EXTS


def iter_media_files(roots: Iterable[Path]) -> Iterable[Path]:
    for root in roots:
        if not root.exists():
            print(f"[attention] Dossier introuvable : {root}", file=sys.stderr)
            continue
        for p in root.rglob("*"):
            if p.is_file() and is_media_file(p):
                yield p


def find_year_in_nearby_html(p: Path) -> int | None:
    """Cherche une année dans les fichiers .html proches (très utile pour les exports Facebook)."""
    for dist in range(4):
        try:
            parent = p.parents[dist]
        except (IndexError, AttributeError):
            parent = p.parent
        for h in list(parent.glob("*.html"))[:5]:
            try:
                txt = h.read_text(encoding="utf-8", errors="ignore")
                # Années nues
                for m in re.finditer(r'\b(19|20)\d{2}\b', txt):
                    y = int(m.group(0))
                    if 1990 <= y <= 2035:
                        return y
                # Dates françaises "12 janvier 2018"
                for m in re.finditer(r'\d{1,2}\s+[a-zéûa-z]+\s+(20\d{2})', txt, re.I):
                    y = int(m.group(1))
                    if 1990 <= y <= 2035:
                        return y
            except Exception:
                continue
    return None


def get_media_year(p: Path) -> int | None:
    """Extrait une année depuis le nom/chemin ou fichiers HTML proches, fallback mtime."""
    # 1. Année dans nom ou chemin (bon pour Google, parfois FB)
    haystack = " ".join([str(p.name)] + [str(part) for part in p.parts])
    for m in re.finditer(r'\b(19|20)\d{2}\b', haystack):
        y = int(m.group(0))
        if 1990 <= y <= 2035:
            return y

    # 2. Fichiers HTML à proximité (spécialement utile Facebook)
    y = find_year_in_nearby_html(p)
    if y:
        return y

    # 3. Fallback mtime (souvent imprécis sur exports FB)
    try:
        y = datetime.fromtimestamp(p.stat().st_mtime).year
        if 1990 <= y <= 2035:
            return y
    except Exception:
        pass
    return None


def clean_relative_path(rel: Path) -> Path:
    """Nettoie les segments parasites (Takeout, facebook-xxx- date, etc.)."""
    cleaned = []
    for part in rel.parts:
        low = part.lower()
        if (
            part in {"Takeout", "takeout"}
            or low.startswith("takeout-")
            or low.startswith("facebook-") and len(part) > 12
        ):
            continue
        cleaned.append(part)
    return Path(*cleaned) if cleaned else Path(rel.name)


def extract_media(
    inputs: list[Path],
    output: Path,
    *,
    flatten: bool = False,
    by_year: bool = False,
    dry_run: bool = False,
    verbose: bool = False,
) -> dict[str, Any]:
    output.mkdir(parents=True, exist_ok=True)

    seen: dict[tuple[str, int], Path] = {}
    copied = 0
    skipped_dup = 0
    total_bytes = 0

    files = list(iter_media_files(inputs))
    total_candidates = len(files)

    print(f"Trouvé {total_candidates} fichiers médias candidats dans {len(inputs)} source(s).")

    for src in files:
        key = (src.name, src.stat().st_size)

        if key in seen:
            skipped_dup += 1
            if verbose:
                print(f"  doublon ignoré: {src}")
            continue

        # === Calcul destination ===
        year = get_media_year(src) if by_year else None
        year_dir = str(year) if year else None

        if flatten:
            name = src.name
            base_dir = output / year_dir if year_dir else output
            target = base_dir / name

            if target.exists():
                if target.stat().st_size == src.stat().st_size:
                    skipped_dup += 1
                    seen[key] = target
                    continue
                stem = src.stem
                suffix = src.suffix
                i = 1
                while True:
                    candidate = base_dir / f"{stem}_{i}{suffix}"
                    if not candidate.exists():
                        target = candidate
                        break
                    if candidate.stat().st_size == src.stat().st_size:
                        skipped_dup += 1
                        target = None
                        break
                    i += 1
                if target is None:
                    continue
        else:
            rel = None
            for inp in inputs:
                try:
                    if src.is_relative_to(inp):
                        rel = src.relative_to(inp)
                        break
                except Exception:
                    pass
            if rel is None:
                rel = Path(src.name)
            rel = clean_relative_path(rel)

            if year_dir:
                target = output / year_dir / rel
            else:
                target = output / rel

        target.parent.mkdir(parents=True, exist_ok=True)

        if target.exists():
            try:
                if target.stat().st_size == src.stat().st_size:
                    skipped_dup += 1
                    seen[key] = target
                    continue
            except OSError:
                pass

        if verbose:
            print(f"  {'[dry] ' if dry_run else ''}{src} -> {target}")

        if not dry_run:
            try:
                shutil.copy2(src, target)
            except Exception as e:
                print(f"[erreur] copie impossible {src} : {e}", file=sys.stderr)
                continue

        seen[key] = target
        copied += 1
        total_bytes += src.stat().st_size

        if copied % 200 == 0:
            print(f"  ... {copied} copiés")

    return {
        "copied": copied,
        "skipped_dup": skipped_dup,
        "total_bytes": total_bytes,
        "candidates": total_candidates,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Extrait médias (photos, vidéos, audio) d'un export Facebook.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples :
  python3 facebook-media.py ~/Downloads/facebook-xxx -o ~/facebook-media
  python3 facebook-media.py facebook-theo-2026* --by-year -o ~/fb-medias
  python3 facebook-media.py . --flatten --by-year -n -v
""",
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="Un ou plusieurs dossiers racine d'export Facebook",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("facebook-media"),
        help="Dossier de destination",
    )
    parser.add_argument(
        "--flatten",
        action="store_true",
        help="Copier tous les fichiers à plat",
    )
    parser.add_argument(
        "-y",
        "--by-year",
        "--organize-by-year",
        dest="by_year",
        action="store_true",
        help="Trier par année dans des sous-dossiers (2015/, 2018/, ...)",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Ne rien copier, juste lister",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Afficher chaque opération",
    )

    args = parser.parse_args(argv)

    print("=== Extracteur médias Facebook ===")
    print(f"Entrées  : {', '.join(str(p) for p in args.inputs)}")
    print(f"Sortie   : {args.output}")
    mode = []
    if args.flatten:
        mode.append("FLATTEN")
    if args.by_year:
        mode.append("PAR ANNÉE")
    print(f"Mode     : {' + '.join(mode) if mode else 'structure préservée'}")
    if args.dry_run:
        print("         (DRY-RUN)")
    print()

    result = extract_media(
        inputs=args.inputs,
        output=args.output,
        flatten=args.flatten,
        by_year=args.by_year,
        dry_run=args.dry_run,
        verbose=args.verbose,
    )

    print()
    print("=== Résumé ===")
    print(f"  Fichiers candidats : {result['candidates']}")
    print(f"  Copiés             : {result['copied']}")
    print(f"  Doublons ignorés   : {result['skipped_dup']}")
    print(f"  Volume copié       : {human_size(result['total_bytes'])}")
    if args.dry_run:
        print("  (dry-run : aucun fichier écrit)")
    print(f"\nMédias disponibles dans : {args.output.resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
