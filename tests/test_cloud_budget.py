import pytest

import cloud


def conf(cap, spent):
    return {"cap": cap, "spent": spent}


def test_no_cap_means_no_limit():
    cloud.check_budget(conf(0, 999), 50)


def test_under_cap_passes():
    cloud.check_budget(conf(10, 4), 5.99)


def test_exact_cap_passes():
    cloud.check_budget(conf(10, 4), 6.0)


def test_over_cap_refused():
    with pytest.raises(cloud.CloudError, match="cap"):
        cloud.check_budget(conf(10, 4), 6.01)


def test_pending_jobs_count():
    with pytest.raises(cloud.CloudError):
        cloud.check_budget(conf(10, 4), 3, pending=3.5)


def test_estimate_has_draft_final_both():
    e = cloud.estimate({}, [(10, 1), (5, 0)])
    assert e["both"] == pytest.approx(e["draft"] + e["final"], abs=0.02)
