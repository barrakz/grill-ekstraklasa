import glob
import json
import os
import sys

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from clubs.models import Club
from players.models import Player

DEFAULT_DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), "data"
)
VALID_POSITIONS = {code for code, _ in Player.POSITION_CHOICES}


class DryRunRollback(Exception):
    pass


class Command(BaseCommand):
    """
    Synchronizacja kadr z plików JSON (format: README.md obok).

    Idempotentna i bez kasowania:
    - brakujące kluby i zawodników tworzy,
    - istniejących (ta sama nazwa w tym samym klubie) aktualizuje (pozycja, narodowość) i aktywuje,
    - zawodnika o tej samej nazwie z innego klubu przenosi (transfer) — zostają mu oceny i komentarze,
    - zawodników klubu, których nie ma w pliku, oznacza jako nieaktywnych (is_active=False).

    python manage.py import_players                 # wszystkie pliki z data/
    python manage.py import_players widzew          # jeden plik (data/widzew.json albo pełna ścieżka)
    python manage.py import_players --dry-run       # tylko raport, bez zmian w bazie
    python manage.py import_players - < kadra.json  # plik ze standardowego wejścia (np. docker compose exec -T)
    """

    help = "Synchronizuj kadry z plików JSON: tworzy i aktualizuje zawodników, odchodzących oznacza jako nieaktywnych"

    def add_arguments(self, parser):
        parser.add_argument("filename", nargs="?", type=str, help="Plik JSON (nazwa w katalogu danych albo ścieżka)")
        parser.add_argument("--data-dir", default=DEFAULT_DATA_DIR, help="Katalog z plikami JSON")
        parser.add_argument("--dry-run", action="store_true", help="Pokaż zmiany i wycofaj transakcję")

    def handle(self, *args, **options):
        json_files = self._resolve_files(options["filename"], options["data_dir"])
        self.stats = {"clubs_created": 0, "created": 0, "updated": 0, "unchanged": 0,
                      "transferred": 0, "reactivated": 0, "deactivated": 0}
        try:
            with transaction.atomic():
                for json_file in json_files:
                    self._import_file(json_file)
                if options["dry_run"]:
                    raise DryRunRollback
        except DryRunRollback:
            self.stdout.write(self.style.WARNING("DRY RUN: zmiany wycofane"))

        summary = ", ".join(f"{k}: {v}" for k, v in self.stats.items())
        self.stdout.write(self.style.SUCCESS(f"Podsumowanie ({len(json_files)} plików): {summary}"))

    def _resolve_files(self, filename, data_dir):
        if filename == "-":
            return ["-"]
        if filename:
            candidates = [filename, os.path.join(data_dir, filename)]
            if not filename.endswith(".json"):
                candidates += [f"{c}.json" for c in candidates]
            for candidate in candidates:
                if os.path.isfile(candidate):
                    return [candidate]
            raise CommandError(f"Nie znaleziono pliku: {filename} (katalog: {data_dir})")
        files = sorted(glob.glob(os.path.join(data_dir, "*.json")))
        if not files:
            raise CommandError(f"Brak plików JSON w {data_dir}")
        return files

    def _load(self, json_file):
        try:
            if json_file == "-":
                data = json.load(sys.stdin)
            else:
                with open(json_file, encoding="utf-8") as fh:
                    data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise CommandError(f"Niepoprawny JSON w {json_file}: {exc}") from exc
        if not isinstance(data, list):
            raise CommandError(f"{json_file}: oczekiwana lista zawodników")
        return data

    def _get_club(self, name):
        club = Club.objects.filter(name__iexact=name).first()
        if club:
            return club
        club = Club.objects.create(name=name, city=name.split(" ")[-1])
        self.stats["clubs_created"] += 1
        self.stdout.write(f"+ klub: {name}")
        return club

    def _import_file(self, json_file):
        self.stdout.write(self.style.MIGRATE_HEADING(f"Plik: {os.path.basename(json_file)}"))
        seen_by_club = {}

        for row in self._load(json_file):
            name = (row.get("name") or "").strip()
            club_name = (row.get("club") or "").strip()
            position = (row.get("position") or "").strip().upper()
            nationality = (row.get("country") or "").strip()
            if not name or not club_name:
                self.stdout.write(self.style.WARNING(f"Pominięto wiersz bez nazwy lub klubu: {row}"))
                continue
            if position not in VALID_POSITIONS:
                raise CommandError(f"{json_file}: {name} ma nieznaną pozycję {position!r} (GK/DF/MF/FW)")

            club = self._get_club(club_name)
            seen = seen_by_club.setdefault(club.id, set())
            player = Player.objects.filter(name=name, club=club).order_by("id").first()
            transferred = False

            if player is None:
                # Transfer: dokładnie jeden zawodnik o tej nazwie w innym klubie, którego ten import jeszcze nie przypisał.
                elsewhere = list(Player.objects.filter(name=name).exclude(club=club)[:2])
                already_seen = any(elsewhere and elsewhere[0].id in ids for ids in seen_by_club.values())
                if len(elsewhere) == 1 and not already_seen:
                    player = elsewhere[0]
                    self.stdout.write(f"~ transfer: {name} ({player.club} -> {club})")
                    player.club = club
                    transferred = True
                    self.stats["transferred"] += 1

            if player is None:
                player = Player.objects.create(name=name, club=club, position=position, nationality=nationality)
                self.stats["created"] += 1
                self.stdout.write(f"+ {name} ({club})")
            else:
                changed = transferred or player.position != position or not player.is_active
                if nationality and player.nationality != nationality:
                    changed = True
                    player.nationality = nationality
                if not player.is_active:
                    self.stats["reactivated"] += 1
                    self.stdout.write(f"↑ ponownie aktywny: {name}")
                player.position = position
                player.is_active = True
                if changed:
                    player.save()
                    self.stats["updated"] += 1
                else:
                    self.stats["unchanged"] += 1
            seen.add(player.id)

        for club_id, ids in seen_by_club.items():
            leaving = Player.objects.filter(club_id=club_id, is_active=True).exclude(id__in=ids)
            for player in leaving:
                self.stdout.write(self.style.WARNING(f"- nieaktywny (spoza kadry): {player.name} ({player.club})"))
            self.stats["deactivated"] += leaving.update(is_active=False)
