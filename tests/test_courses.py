import pytest

from channelcrew_lessons import courses, languages


@pytest.mark.parametrize("name", courses.built_in())
def test_starter_courses_follow_the_teaching_rule(cfg, name):
    if name != "python":
        courses.add(cfg, name)
    course = courses.load(cfg, name)
    ids = [courses.lesson(course, n + 1)["id"] for n in range(len(course["lessons"]))]
    assert len(set(ids)) == len(ids) >= 8


def rules(*lessons):
    return courses.problems({"name": "x", "language": "python", "lessons": [{"goal": "g", **x} for x in lessons]})


def test_teaching_rule():
    assert rules({"teaches": "a"}, {"teaches": "b"}, {"compares": ["a", "b"]}) == []
    assert "no lesson of its own" in rules({"teaches": "a"}, {"compares": ["a", "b"]}, {"teaches": "b"})[0]
    assert "not taught before" in rules({"teaches": "a", "needs": ["b"]}, {"teaches": "b"})[0]
    assert "more than one idea" in rules({"teaches": ["a", "b"]})[0]
    assert "again" in rules({"teaches": "a"}, {"teaches": "A"})[0]
    assert rules({"teaches": "a b"}, {"teaches": "a-b"})
    assert courses.problems([]) and courses.problems({"lessons": ["x"]})


def test_adding_never_overwrites(cfg):
    with pytest.raises(ValueError, match="already have"):
        courses.add(cfg, "python")
    with pytest.raises(ValueError, match="no starter course"):
        courses.add(cfg, "../python")


def test_own_language_and_bad_profiles(cfg):
    cfg["languages"] = {"ruby": {"name": "Ruby", "image": "ruby:3-slim", "file": "a.rb", "run": "ruby a.rb"},
                        "bad": {"name": "B", "image": "--privileged", "file": "a", "run": "a"},
                        "bad2": {"name": "B", "image": "a", "file": "../a", "run": "a"}}
    assert languages.get(cfg, "ruby")["max_lines"] == 12
    for name in ("bad", "bad2", "none"):
        with pytest.raises(ValueError):
            languages.get(cfg, name)
