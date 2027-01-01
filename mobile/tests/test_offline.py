"""Pruebas de lo guardado sin conexión, sin Kivy."""

import os
import tempfile
import unittest
from datetime import datetime

from h2olab.core.errors import ApiError, ConnectionFailed, ResponseTimeout
from h2olab.core.samples import STEP_PLACE, SampleDraft
from h2olab.core.settings import Settings
from h2olab.core.storage import JsonFile
from h2olab.offline import policy
from h2olab.offline.catalog import PlaceCatalog
from h2olab.offline.items import build_item, restore_draft
from h2olab.offline.store import REJECTED, QueueStore
from tests.fakes import MemoryStore

SERVER = "http://laboratorio:8000"
NOW = datetime(2026, 12, 31, 7, 5)


def make_item(user_id=1, server=SERVER, now=NOW, previous=None):
    draft = SampleDraft.create_new((1, 2), now)
    draft.set_value("documento", "55")
    draft.set_value("NombreCompleto", "PRUEBA")
    return build_item(draft, draft.build_payload(), server, user_id, previous, now)


class QueueStoreTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.path = os.path.join(self.folder.name, "pending")
        self.store = QueueStore(self.path)

    def write(self, name, content):
        os.makedirs(self.path, exist_ok=True)
        with open(os.path.join(self.path, name), "w", encoding="utf-8") as handle:
            handle.write(content)

    def test_items_survive_restart_in_capture_order_and_only_for_their_owner(self):
        later, earlier = make_item(now=datetime(2026, 12, 31, 9)), make_item()
        for item in (later, earlier, make_item(user_id=2), make_item(server="http://otro:8000")):
            self.store.save(item)

        found = QueueStore(self.path).list_items(SERVER, 1)

        self.assertEqual([item["key"] for item in found], [earlier["key"], later["key"]])

    def test_damaged_file_is_set_aside_without_losing_the_others(self):
        self.store.save(make_item())
        self.write("roto.json", '{"key": ')
        self.write("otro.json", '[1, 2]')

        with self.assertLogs("h2olab", "ERROR"):
            found = self.store.list_items(SERVER, 1)

        self.assertEqual((len(found), self.store.count_damaged()), (1, 2))
        self.assertTrue(os.path.exists(os.path.join(self.path, "roto.json.damaged")))

    def test_write_cut_in_half_does_not_touch_the_saved_item(self):
        item = make_item()
        self.store.save(item)
        self.write(f"{item['key']}.json.tmp", '{"key": ')

        self.assertEqual(self.store.list_items(SERVER, 1), [item])
        self.assertEqual(self.store.count_damaged(), 0)

    def test_renewed_key_is_written_in_the_same_file(self):
        item = make_item()
        self.store.save(item)
        renewed = {**item, "key": "otra"}

        self.store.save(renewed)

        self.assertEqual(os.listdir(self.path), [f"{item['key']}.json"])
        self.assertEqual((self.store.find("otra"), self.store.find(item["key"])), (renewed, None))
        self.store.remove("otra")
        self.assertEqual(os.listdir(self.path), [])

    def test_removing_twice_is_harmless(self):
        item = make_item()
        self.store.save(item)

        self.store.remove(item["key"])
        self.store.remove(item["key"])

        self.assertIsNone(self.store.find(item["key"]))


class ItemTest(unittest.TestCase):
    def test_correction_opens_at_the_rejected_field_with_the_same_key_and_time(self):
        item = {**make_item(), "state": REJECTED, "fields": {"direccion": "No es válida."}}

        draft = restore_draft(item)
        again = build_item(draft, draft.build_payload(), SERVER, 1, item, datetime(2027, 1, 1))

        self.assertEqual((draft.step, draft.send_key), (STEP_PLACE, item["key"]))
        self.assertEqual(again["captured_at"], "2026-12-31T07:05:00")
        self.assertEqual(again["payload"], item["payload"])


class PolicyTest(unittest.TestCase):
    def test_each_answer_has_its_outcome(self):
        cases = [(None, policy.SENT), (ConnectionFailed(), policy.WAIT), (ResponseTimeout(), policy.WAIT),
                 (ApiError("x", 401), policy.SESSION), (ApiError("x", 403), policy.REJECTED),
                 (ApiError("x", 409), policy.REJECTED), (ApiError("x", 422), policy.REJECTED),
                 (ApiError("x", 429), policy.WAIT), (ApiError("x", 503), policy.WAIT),
                 (ApiError("x", 404), policy.WAIT), (ApiError("x", 200), policy.WAIT)]
        for error, outcome in cases:
            with self.subTest(error=error and error.status):
                self.assertEqual(policy.classify(error), outcome)

    def test_only_a_valid_sample_number_confirms(self):
        for saved in (None, {}, [], "ok", {"id_muestra": None}, {"id_muestra": 0}, {"id_muestra": "x"}):
            with self.subTest(saved=saved):
                self.assertEqual(policy.classify(policy.check_confirmation(saved, None)), policy.WAIT)
        for saved in ({"id_muestra": 5}, {"id_muestra": "5"}):
            self.assertIsNone(policy.check_confirmation(saved, None))
        failure = ApiError("x", 500)
        self.assertIs(policy.check_confirmation(None, failure), failure)

    def test_wait_grows_up_to_a_ceiling(self):
        def longest(_low, high):
            return high

        server = [policy.calculate_delay(n, ApiError("x", 500), longest) for n in (1, 2, 3, 20)]
        offline = policy.calculate_delay(20, ConnectionFailed(), longest)

        self.assertEqual((server, offline), ([10, 20, 40, 300], 30))


class PlaceCatalogTest(unittest.TestCase):
    def test_lists_are_kept_per_server(self):
        with tempfile.TemporaryDirectory() as folder:
            settings = Settings(MemoryStore())
            catalog = PlaceCatalog(JsonFile(os.path.join(folder, "places.json")), settings)
            catalog.save_departments([{"id_departamento": 1}, {"id_departamento": 2}])
            catalog.save_municipalities(1, [{"id_municipio": 9}])

            self.assertEqual((catalog.list_municipalities(1), catalog.find_missing_department()),
                             ([{"id_municipio": 9}], 2))
            settings.save_server_url("otro")
            self.assertEqual(catalog.list_departments(), [])


if __name__ == "__main__":
    unittest.main()
