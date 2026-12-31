import importlib.machinery
import importlib.util
import pathlib
import unittest
from datetime import datetime, timedelta, timezone

SPEC = importlib.util.spec_from_loader(
    "prgauge",
    importlib.machinery.SourceFileLoader(
        "prgauge", str(pathlib.Path(__file__).resolve().parent.parent / "prgauge")
    ),
)
prgauge = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prgauge)

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)
ME = 943


def stamp(delta):
    return (NOW - delta).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def mr_event(action, project=743, iid=100, delta=timedelta(hours=1)):
    return {
        "action_name": action,
        "target_type": "MergeRequest",
        "project_id": project,
        "target_iid": iid,
        "author_id": ME,
        "created_at": stamp(delta),
    }


def note_event(iid=200, note_type="Note", noteable="MergeRequest", delta=timedelta(hours=1)):
    return {
        "action_name": "commented on",
        "target_type": note_type,
        "project_id": 743,
        "author_id": ME,
        "created_at": stamp(delta),
        "note": {"type": note_type, "noteable_type": noteable, "noteable_iid": iid},
    }


def summarize(events, authors=None):
    authors = authors or {}
    return prgauge.summarize(events, NOW, ME, lambda key: authors.get(key, 999))


class BucketTest(unittest.TestCase):
    def test_each_window_gets_only_events_inside_it(self):
        events = [
            mr_event("approved", iid=1, delta=timedelta(hours=2)),
            mr_event("approved", iid=2, delta=timedelta(days=3)),
            mr_event("approved", iid=3, delta=timedelta(days=10)),
            mr_event("approved", iid=4, delta=timedelta(days=100)),
        ]
        counts = summarize(events)
        self.assertEqual(counts["last day"][1], 1)
        self.assertEqual(counts["last week"][1], 2)
        self.assertEqual(counts["last month"][1], 3)
        self.assertEqual(counts["last year"][1], 4)

    def test_event_exactly_on_the_boundary_counts(self):
        counts = summarize([mr_event("approved", delta=timedelta(days=7))])
        self.assertEqual(counts["last week"][1], 1)
        self.assertEqual(counts["last day"][1], 0)

    def test_event_older_than_a_year_is_dropped(self):
        counts = summarize([mr_event("approved", delta=timedelta(days=366))])
        self.assertEqual(counts["last year"][1], 0)


class CreatedKeyTest(unittest.TestCase):
    def test_opened_merge_request_is_created(self):
        self.assertEqual(prgauge.created_key(mr_event("opened", iid=7)), (743, 7))

    def test_created_merge_request_is_created(self):
        self.assertEqual(prgauge.created_key(mr_event("created", iid=7)), (743, 7))

    def test_opened_issue_is_not_a_merge_request(self):
        event = mr_event("opened", iid=1)
        event["target_type"] = "Issue"
        self.assertIsNone(prgauge.created_key(event))

    def test_pushes_are_ignored(self):
        self.assertIsNone(prgauge.created_key({"action_name": "pushed to"}))


class ReviewedKeyTest(unittest.TestCase):
    def test_formal_actions_on_merge_requests(self):
        for action in ("approved", "closed", "declined"):
            with self.subTest(action=action):
                self.assertEqual(prgauge.reviewed_key(mr_event(action, iid=8)), (743, 8))

    def test_note_types_on_merge_requests(self):
        for note_type in ("Note", "DiffNote", "DiscussionNote"):
            with self.subTest(note_type=note_type):
                self.assertEqual(
                    prgauge.reviewed_key(note_event(iid=9, note_type=note_type)), (743, 9)
                )

    def test_comment_on_issue_is_not_a_review(self):
        self.assertIsNone(prgauge.reviewed_key(note_event(noteable="Issue")))

    def test_comment_events_are_not_handled_by_the_action_branch(self):
        event = mr_event("commented on", iid=10)
        event["note"] = None
        self.assertIsNone(prgauge.reviewed_key(event))


class SelfMergeRequestTest(unittest.TestCase):
    def test_comments_on_own_merge_requests_are_not_reviews(self):
        events = [note_event(iid=11), note_event(iid=12, note_type="DiffNote")]
        counts = summarize(events, authors={(743, 11): ME, (743, 12): ME})
        self.assertEqual(counts["last year"][1], 0)

    def test_closing_own_merge_request_is_not_a_review(self):
        counts = summarize([mr_event("closed", iid=13)], authors={(743, 13): ME})
        self.assertEqual(counts["last year"][1], 0)

    def test_closing_someone_elses_merge_request_is_a_review(self):
        counts = summarize([mr_event("closed", iid=14)], authors={(743, 14): 7})
        self.assertEqual(counts["last year"][1], 1)

    def test_own_merge_requests_still_count_as_created(self):
        counts = summarize([mr_event("opened", iid=15)], authors={(743, 15): ME})
        self.assertEqual(counts["last year"][0], 1)


class DedupeTest(unittest.TestCase):
    def test_many_comments_on_one_merge_request_count_once(self):
        events = [note_event(iid=16, delta=timedelta(hours=i)) for i in (1, 2, 3, 4)]
        counts = summarize(events)
        self.assertEqual(counts["last day"][1], 1)

    def test_the_same_merge_request_counts_once_per_window(self):
        events = [note_event(iid=17, delta=timedelta(days=d)) for d in (2, 20)]
        counts = summarize(events)
        self.assertEqual(counts["last week"][1], 1)
        self.assertEqual(counts["last month"][1], 1)
        self.assertEqual(counts["last year"][1], 1)

    def test_same_iid_in_different_projects_is_two_merge_requests(self):
        events = [note_event(iid=18), note_event(iid=18)]
        events[1]["project_id"] = 999
        self.assertEqual(summarize(events)["last year"][1], 2)

    def test_unresolved_author_is_counted_not_dropped(self):
        counts = summarize([note_event(iid=19)], authors={(743, 19): None})
        self.assertEqual(counts["last year"][1], 1)


class ParseTest(unittest.TestCase):
    def test_zulu_timestamp_is_aware(self):
        self.assertEqual(
            prgauge.parse("2026-12-19T07:40:08.623Z"),
            datetime(2026, 12, 19, 7, 40, 8, 623000, tzinfo=timezone.utc),
        )

    def test_offset_less_timestamp_is_assumed_utc(self):
        self.assertEqual(
            prgauge.parse("2026-12-19T07:40:08"),
            datetime(2026, 12, 19, 7, 40, 8, tzinfo=timezone.utc),
        )


class EventsPaginationTest(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.original = prgauge.gitlab_request

    def tearDown(self):
        prgauge.gitlab_request = self.original

    def test_empty_page_does_not_stop_and_next_link_is_followed(self):
        page2 = "https://gitlab.suse.de/api/v4/events?after=x&page=2"

        def fake(url, token, with_headers=False):
            self.calls.append(url)
            if url.endswith("page=2"):
                return [mr_event("approved")], {"Link": ""}
            return [], {"Link": f'<{page2}>; rel="next"'}

        prgauge.gitlab_request = fake
        events = list(prgauge.gitlab_events(NOW, "token"))
        self.assertEqual(len(events), 1)
        self.assertEqual(len(self.calls), 2)

    def test_after_date_is_a_day_past_the_oldest_window(self):
        def fake(url, token, with_headers=False):
            self.calls.append(url)
            return [], {"Link": ""}

        prgauge.gitlab_request = fake
        list(prgauge.gitlab_events(NOW, "token"))
        expected = (NOW - timedelta(days=366)).date().isoformat()
        self.assertTrue(self.calls[0].endswith(f"after={expected}&per_page=100&sort=desc"))


if __name__ == "__main__":
    unittest.main()
