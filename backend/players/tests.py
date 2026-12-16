from clubs.models import Club
from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase

from .models import Player


class PlayerApiListTest(APITestCase):
    def setUp(self):
        self.club = Club.objects.create(name="Test Club", city="Test City")
        Player.objects.create(
            name="Test Player 1", position="FW", club=self.club, nationality="PL"
        )
        Player.objects.create(
            name="Test Player 2", position="MF", club=self.club, nationality="PL"
        )
        self.url = reverse("player-list")

    def test_get_players_list(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 2)
        names = [player["name"] for player in response.data['results']]
        self.assertIn("Test Player 1", names)
        self.assertIn("Test Player 2", names)
        print("Test: Players list contains:", names)


class PlayerPermissionsTest(APITestCase):
    def setUp(self):
        self.club = Club.objects.create(name="Test Club", city="Test City")
        self.player = Player.objects.create(
            name="Protected Player", position="FW", club=self.club, nationality="PL"
        )
        self.user = User.objects.create_user(username="regular", password="testpass")
        self.admin = User.objects.create_user(
            username="admin",
            password="testpass",
            is_staff=True,
        )

    def test_regular_user_cannot_update_player(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.patch(
            reverse("player-detail", args=[self.player.id]),
            {"name": "Changed Name"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_admin_can_update_player(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.patch(
            reverse("player-detail", args=[self.player.id]),
            {"name": "Changed Name"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.player.refresh_from_db()
        self.assertEqual(self.player.name, "Changed Name")


class ImportPlayersCommandTest(APITestCase):
    """import_players nie kasuje: odchodzący -> is_active=False, oceny i komentarze zostają."""

    def setUp(self):
        import tempfile

        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.user = User.objects.create_user(username="kibic", password="haslo12345")

    def _write(self, filename, rows):
        import json
        import os

        path = os.path.join(self.tmp.name, filename)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(rows, fh, ensure_ascii=False)
        return path

    def _import(self, *args):
        from io import StringIO

        from django.core.management import call_command

        out = StringIO()
        call_command("import_players", *args, "--data-dir", self.tmp.name, stdout=out)
        return out.getvalue()

    def _row(self, name, club="Widzew Łódź", position="MF", country="Polska"):
        return {"name": name, "position": position, "country": country, "club": club}

    def test_departing_player_is_deactivated_not_deleted(self):
        from comments.models import Comment
        from ratings.models import Rating

        self._write("widzew.json", [self._row("Jan Stary"), self._row("Adam Nowy")])
        self._import()
        old = Player.objects.get(name="Jan Stary")
        Rating.objects.create(player=old, user=self.user, value=3)
        Comment.objects.create(player=old, user=self.user, content="Grill!")

        self._write("widzew.json", [self._row("Adam Nowy"), self._row("Piotr Świeży", position="FW")])
        self._import()

        old.refresh_from_db()
        self.assertFalse(old.is_active)
        self.assertEqual(Rating.objects.filter(player=old).count(), 1)
        self.assertEqual(Comment.objects.filter(player=old).count(), 1)
        self.assertTrue(Player.objects.get(name="Piotr Świeży").is_active)
        self.assertEqual(Player.objects.count(), 3)

    def test_import_is_idempotent_and_updates_fields(self):
        self._write("widzew.json", [self._row("Adam Nowy", position="DF")])
        self._import()
        self._import()
        self.assertEqual(Player.objects.filter(name="Adam Nowy").count(), 1)
        self.assertEqual(Club.objects.filter(name="Widzew Łódź").count(), 1)

        self._write("widzew.json", [self._row("Adam Nowy", position="MF")])
        out = self._import()
        self.assertEqual(Player.objects.get(name="Adam Nowy").position, "MF")
        self.assertIn("created: 0", out)

    def test_returning_player_is_reactivated(self):
        self._write("widzew.json", [self._row("Jan Stary"), self._row("Adam Nowy")])
        self._import()
        self._write("widzew.json", [self._row("Adam Nowy")])
        self._import()
        self._write("widzew.json", [self._row("Jan Stary"), self._row("Adam Nowy")])
        self._import()
        self.assertTrue(Player.objects.get(name="Jan Stary").is_active)
        self.assertEqual(Player.objects.filter(name="Jan Stary").count(), 1)

    def test_transfer_keeps_player_record(self):
        from ratings.models import Rating

        self._write("widzew.json", [self._row("Jan Wędrowny")])
        self._import()
        player = Player.objects.get(name="Jan Wędrowny")
        Rating.objects.create(player=player, user=self.user, value=8)

        self._write("widzew.json", [])
        self._write("lech.json", [self._row("Jan Wędrowny", club="Lech Poznań")])
        out = self._import("lech")

        player.refresh_from_db()
        self.assertIn("transfer", out)
        self.assertEqual(player.club.name, "Lech Poznań")
        self.assertTrue(player.is_active)
        self.assertEqual(Rating.objects.filter(player=player).count(), 1)

    def test_import_from_stdin(self):
        import io
        import json
        from unittest import mock

        payload = json.dumps([self._row("Adam Stdin")])
        with mock.patch("sys.stdin", io.StringIO(payload)):
            self._import("-")
        self.assertTrue(Player.objects.filter(name="Adam Stdin", is_active=True).exists())

    def test_dry_run_changes_nothing(self):
        clubs_before = Club.objects.count()
        self._write("widzew.json", [self._row("Adam Nowy")])
        self._import("--dry-run")
        self.assertFalse(Player.objects.exists())
        self.assertEqual(Club.objects.count(), clubs_before)

    def test_inactive_players_hidden_from_list_but_profile_works(self):
        club = Club.objects.create(name="Widzew Łódź", city="Łódź")
        Player.objects.create(name="Aktywny", club=club, position="MF", nationality="Polska")
        gone = Player.objects.create(name="Odszedł", club=club, position="MF", nationality="Polska", is_active=False)

        names = [p["name"] for p in self._results(self.client.get(reverse("player-list")).json())]
        self.assertEqual(names, ["Aktywny"])
        all_names = {p["name"] for p in self._results(self.client.get(reverse("player-list") + "?include_inactive=1").json())}
        self.assertEqual(all_names, {"Aktywny", "Odszedł"})
        self.assertEqual(self.client.get(reverse("player-detail", args=[gone.pk])).status_code, 200)

    @staticmethod
    def _results(payload):
        return payload["results"] if isinstance(payload, dict) else payload
