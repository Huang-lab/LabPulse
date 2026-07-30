import unittest

from scripts.fetch_activity import aggregate


def repo(full_name):
    owner, name = full_name.split("/", 1)
    return {
        "name": name,
        "full_name": full_name,
        "owner": owner,
        "private": True,
        "archived": False,
        "fork": False,
        "html_url": f"https://github.com/{full_name}",
        "default_branch": "main",
        "created_at": None,
        "pushed_at": None,
    }


def commit(date, login, name=None):
    return {
        "date": date,
        "login": login,
        "name": name or login,
        "email": None,
        "avatar": f"https://example.test/{login}.png",
        "url": f"https://github.com/{login}",
        "add": 3,
        "del": 1,
    }


def config(scoped_repo):
    return {
        "owners": ["Huang-lab"],
        "author_aliases": {},
        "repo_author_aliases": {
            scoped_repo: {"RitataLU": ["claude", "Claude"]}
        },
        "exclude_authors": ["claude"],
        "lab_members": [],
        "max_lines_per_commit": 10000,
    }


class RepoAuthorAliasesTest(unittest.TestCase):
    def test_scoped_alias_overrides_exclusion_and_merges_with_human(self):
        full_name = "Huang-lab/Cancer-risk-MSM"
        caches = {
            full_name: {
                "commits": {
                    "agent": commit("2026-07-30", "claude", "Claude"),
                    "human": commit("2026-07-17", "RitataLU", "Rita Lu"),
                }
            }
        }

        data = aggregate(caches, [repo(full_name)], config(full_name))

        self.assertEqual(len(data["authors"]), 1)
        self.assertEqual(data["authors"][0]["login"], "RitataLU")
        self.assertEqual(
            [(row[2], row[3]) for row in data["rows"]],
            [("2026-07-17", 1), ("2026-07-30", 1)],
        )

    def test_alias_does_not_leak_to_another_repo(self):
        rita_repo = "Huang-lab/Cancer-risk-MSM"
        other_repo = "Huang-lab/Someone-elses-work"
        caches = {
            rita_repo: {
                "commits": {"rita-agent": commit("2026-07-30", "claude")}
            },
            other_repo: {
                "commits": {"other-agent": commit("2026-07-30", "claude")}
            },
        }

        data = aggregate(
            caches,
            [repo(rita_repo), repo(other_repo)],
            config(rita_repo),
        )

        self.assertEqual([a["display"] for a in data["authors"]], ["RitataLU"])
        self.assertEqual(len(data["rows"]), 1)
        self.assertEqual(data["rows"][0][0], 0)

    def test_alias_only_record_does_not_expose_agent_profile(self):
        full_name = "Huang-lab/Cancer-risk-MSM"
        caches = {
            full_name: {
                "commits": {"agent": commit("2026-07-30", "claude", "Claude")}
            }
        }

        data = aggregate(caches, [repo(full_name)], config(full_name))

        self.assertEqual(data["authors"][0]["display"], "RitataLU")
        self.assertIsNone(data["authors"][0]["login"])
        self.assertIsNone(data["authors"][0]["avatar"])
        self.assertIsNone(data["authors"][0]["url"])


if __name__ == "__main__":
    unittest.main()
