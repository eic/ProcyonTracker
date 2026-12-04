"""advance.py records a stage only on a merged, marked pull request of a trusted repository."""

import base64

import advance

T = "eic/ProcyonTracker"
MARK = '<!--procyon-fixes:v1 {"issue":"eic/ProcyonTracker#1"}-->'
SHA, PIN_OLD, PIN_NEW = "a" * 40, "b" * 40, "c" * 40


def world(*, repo="eic/ProcyonAnalyses", merged=True, body=MARK, labels=(), pin=PIN_OLD, cls="plan", refs=1):
    issue = {
        "number": 1,
        "labels": [{"name": name} for name in labels],
        "body": f'<!--procyon-tracker:v1 {{"class":"{cls}","analysis":"A/B","target":"T0.2","key":"k"}}-->',
    }
    event = {"event": "cross-referenced", "source": {"issue": {"number": 7, "pull_request": {}, "repository": {"full_name": repo}}}}
    answers = {
        f"repos/{T}/issues?state=open&per_page=100&page=1": [issue],
        f"repos/{T}/issues/1/timeline?per_page=100&page=1": [event] * refs + [{"event": "labeled"}],
        f"repos/{repo}/pulls/7": {"number": 7, "merged": merged, "body": body, "merge_commit_sha": SHA, "html_url": f"https://github.com/{repo}/pull/7"},
        "repos/eic/Procyon/contents/plans.lock": {"content": base64.b64encode(f'repository = "x"\ncommit = "{pin}"\n'.encode()).decode()},
        f"repos/eic/ProcyonAnalyses/compare/{SHA}...{PIN_OLD}": {"status": "behind"},
        f"repos/eic/ProcyonAnalyses/compare/{SHA}...{PIN_NEW}": {"status": "ahead"},
    }
    return issue, answers.get


def labels(**kwargs):
    issue, get = world(**kwargs)
    return [label for label, _ in advance.decide(issue, T, get)]


def test_a_merged_amendment_is_fix_merged_and_not_rolled_out_before_the_pin_moves():
    assert labels() == ["fix-merged"]


def test_the_pin_containing_the_amendment_rolls_it_out():
    assert labels(pin=PIN_NEW) == ["fix-merged", "rolled-out"]
    assert labels(pin=PIN_NEW, labels=["fix-merged"]) == ["rolled-out"]
    assert labels(pin=PIN_NEW, labels=["fix-merged", "rolled-out"]) == []


def test_nothing_without_a_merge_a_marker_or_a_trusted_repository():
    assert labels(merged=False) == []
    assert labels(body="Tracker: eic/ProcyonTracker#1") == []
    assert labels(body=MARK.replace("#1", "#2")) == []
    assert labels(body=MARK.replace("eic/ProcyonTracker", "alice/Tracker")) == []
    assert labels(repo="alice/ProcyonAnalyses") == []
    assert labels(refs=0) == []


def test_a_declined_issue_is_left_alone():
    assert labels(labels=["declined"], pin=PIN_NEW) == []


def test_only_a_plan_issue_is_rolled_out_by_the_pin():
    assert labels(cls="framework", repo="eic/ProcyonWorker", pin=PIN_NEW) == ["fix-merged"]
    assert labels(labels=["class: stack"], pin=PIN_NEW) == ["fix-merged"]


def test_a_plan_issue_fixed_outside_the_plans_is_not_rolled_out_by_the_pin():
    assert labels(repo="eic/Procyon", pin=PIN_NEW) == ["fix-merged"]


def test_malformed_markers_fix_nothing():
    for body in ("<!--procyon-fixes:v1 {not json}-->", '<!--procyon-fixes:v1 {"issue":7}-->', '<!--procyon-fixes:v1 ["x"]-->', None):
        assert advance.fixes(body, T) == set()
    assert advance.fixes(MARK + "\n" + MARK.replace("#1", "#3"), "EIC/procyontracker") == {1, 3}


def test_main_labels_and_comments_once_and_dry_run_writes_nothing(capsys):
    _, get = world(pin=PIN_NEW)
    sent = []
    advance.main([], get=get, send=lambda path, method, data: sent.append((path.rsplit("/", 1)[1], data)))
    assert [kind for kind, _ in sent] == ["labels", "comments", "labels", "comments"]
    assert sent[0][1] == {"labels": ["fix-merged"]} and SHA in sent[1][1]["body"] and PIN_NEW in sent[3][1]["body"]
    sent.clear()
    advance.main(["--dry-run"], get=get, send=lambda *a: sent.append(a))
    assert sent == [] and "#1: rolled-out" in capsys.readouterr().out
