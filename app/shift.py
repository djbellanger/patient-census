"""Stories 7.7 and 7.8: what the Clock out button checks, the Handle Cleanup
button, and how the app stops.

Only Handle Cleanup (clean_up) publishes, commits, or pushes, and only when
it's clicked. Nothing here deletes anyone's work. Once the app stops,
scripts/clock_in.sh (still running in the launcher's window) restores the
clean data and closes the window.

This module has no Streamlit code in it, so it can be tested on its own.
"""

import os
import re
import subprocess
import threading

import onboarding
import workbench


def _git(*words):
    """git's answer as text, or None when git can't answer."""
    try:
        result = subprocess.run(["git", *words], cwd=onboarding.ROOT, capture_output=True,
                                text=True, encoding="utf-8", timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.rstrip() if result.returncode == 0 else None


def handoff():
    """What still needs attention, as a list of (heading, detail)."""
    items = []
    changed = _git("status", "--short")
    if changed is None:
        items.append(("Git couldn't check your work", "Run git status in bash before you delete anything."))
    elif changed:
        items.append(("Not committed yet (safe on this computer, but not in git)", changed))
    ahead = _git("rev-list", "--count", "@{upstream}..HEAD")
    if ahead and ahead != "0":
        items.append((f"Not on GitHub yet: {ahead} commit{'s' if ahead != '1' else ''}",
                      "To send your work: git push"))
    waiting = onboarding.waiting_to_publish() + workbench.waiting_to_publish()
    if waiting:
        items.append(("Finished work to publish", "\n".join(waiting)))
    return items


# ---- Handle Cleanup (story 7.8) ----------------------------------------------

# A second check behind .gitignore: these must never reach the public repo.
PRIVATE = re.compile(r"(^|/)(my_work|data|synthea|\.venv)/|(^|/)HANDOFF\.md$|(^|/)\.env$|\.(db|sqlite3?|patch|jks|pem|key)$",
                     re.IGNORECASE)


class CleanupError(Exception):
    """Cleanup stopped. The message says why, and what to do."""


def _run(*words, timeout=60):
    """Run git. Returns (worked, output). It never waits for typed input."""
    quiet = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"}
    try:
        result = subprocess.run(["git", *words], cwd=onboarding.ROOT, capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=timeout, env=quiet,
                                stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        return False, f"git {words[0]} took too long."
    except OSError as exc:
        return False, str(exc)
    return result.returncode == 0, (result.stdout if result.returncode == 0
                                    else result.stderr or result.stdout).strip()


def _must(*words):
    worked, output = _run(*words)
    if not worked:
        raise CleanupError(f"Git stopped at \"git {words[0]}\": {output}")
    return output


def _git_is_running():
    """True, False, or None when that can't be checked."""
    command = ["tasklist"] if os.name == "nt" else ["ps", "-A", "-o", "comm="]
    try:
        result = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return any(re.match(r"(.*/)?git(\.exe)?(\s|$)", line, re.IGNORECASE) for line in result.stdout.splitlines())


def _clear_stale_lock():
    """Remove a lock left by a git command that crashed, never one still in use."""
    lock = onboarding.ROOT / _must("rev-parse", "--git-path", "index.lock")
    if not lock.exists():
        return
    if _git_is_running() is not False:
        raise CleanupError("Another git command is still open, probably a bash window waiting for a commit "
                           "message. In that window press Esc, type :q! and press Enter. Then try again.")
    lock.unlink()


def _check_staged(base):
    """Refuse private files, or an account's email, anywhere in what would be sent."""
    names = _must("diff", "--cached", "--name-only", "--diff-filter=d", base).splitlines()
    found = [n for n in names if PRIVATE.search(n)]
    added = [line for line in _must("diff", "--cached", base).lower().splitlines() if line.startswith("+")]
    if any(a["email"] in line for a in onboarding.accounts() for line in added):
        found.append("an account's email address")
    if found:
        _run("reset", "-q")
        raise CleanupError("Nothing was sent. These look private: " + ", ".join(found))


def clean_up(message):
    """Publish finished work, commit everything, and push. Returns what was done, as lines."""
    done = []
    _clear_stale_lock()
    for path in onboarding.publish_waiting() + workbench.publish_waiting():
        done.append(f"Published {path.name}")
    _must("add", "-A")
    has_upstream, _ = _run("rev-parse", "--verify", "-q", "@{upstream}")
    _check_staged("@{upstream}" if has_upstream else "HEAD")
    if _must("diff", "--cached", "--name-only"):
        _must("commit", "-m", " ".join(message.split()) or "Practice shift")
        done.append("Committed: " + _must("log", "-1", "--format=%s"))
    worked, output = _run("pull", "--rebase", timeout=120)
    if not worked:
        _run("rebase", "--abort")
        raise CleanupError("Your work is committed on this computer, but not on GitHub yet. "
                           f"Git couldn't get the latest version: {output}")
    worked, output = _run("push", timeout=120)
    if not worked:
        raise CleanupError("Your work is committed on this computer, but not on GitHub yet. "
                           f"The push failed: {output}")
    done.append("Pushed to GitHub")
    return done


def stop_soon(seconds=1.5):
    """Stop the whole app, after the goodbye page has had time to show."""
    timer = threading.Timer(seconds, os._exit, [0])
    timer.daemon = True
    timer.start()


# Covers the page, so Streamlit's "connection lost" message stays hidden.
# The page is built in script because Streamlit removes any script that has
# HTML tags inside it.
GOODBYE = """<script>
const add = (parent, tag, text, css) => {
  const el = document.createElement(tag);
  el.textContent = text;
  el.style.cssText = css;
  parent.appendChild(el);
  return el;
};
const page = add(document.documentElement, "main", "", "position:fixed;inset:0;z-index:2147483647;" +
  "display:grid;place-content:center;gap:12px;padding:24px;background:#00616b;color:#fff;" +
  "text-align:center;font-family:Figtree,Segoe UI,system-ui,sans-serif");
add(page, "div", "Wasatch Valley Health", "font-size:16px;font-weight:600");
add(page, "h1", "You're clocked out.", "font-size:42px;font-weight:800;margin:0;color:#fff");
add(page, "div", "Nice work today. You can close this tab.", "font-size:18px");
document.title = "Clocked out";
</script>"""
