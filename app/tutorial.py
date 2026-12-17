"""Show only the record query from the fixed teaching file."""
import ast
from pathlib import Path

from flask import Blueprint, abort, render_template, url_for

from .auth import login_required

bp = Blueprint("tutorial", __name__)

FIX_EXPLANATIONS = {
    1: {
        "before": "The query finds a record by ID without checking its owner. Alice can ask for Bob's ID even though his record is absent from her list.",
        "change": "Adding the owner condition makes both facts necessary: the ID must match, and owner_id must match the authenticated user's ID. Taking that ID from g.user prevents the caller from choosing whose identity to use.",
        "after": "Alice's own record still opens. Bob's record returns 404 to Alice because the authorized query finds no row.",
        "limit": "Apply the same ownership rule to any edit or delete handlers too. This read-route patch does not protect other operations automatically.",
    },
    2: {
        "before": "The app inserts search text into the SQL string. A quote can end the text value, allowing the remaining input to change the query's conditions.",
        "change": "Placeholders keep SQL instructions separate from values. The database treats the entire bound search pattern as data, including quotes and words such as OR. The owner condition keeps its original meaning.",
        "after": "Searching for plan still returns Alice's results. The injection text is searched literally and does not expose Bob's record.",
        "limit": "Binding values prevents this injection; it does not replace authorization. Keep the owner condition, and bind values in the same order as their placeholders.",
    },
    3: {
        "before": "The safe filter tells the template to trust a message as HTML. A saved script is therefore interpreted as code when the preview is displayed.",
        "change": "Removing the filter restores Jinja's HTML escaping. Characters such as < become text representations instead of starting HTML tags, so the browser displays the message rather than executing it.",
        "after": "The existing script appears as text, and No script ran stays unchanged. Ordinary messages remain readable.",
        "limit": "This fix is for plain text placed in an HTML element. JavaScript, URL, and other output contexts need their own handling. Keep the preview sandbox as an additional boundary.",
    },
    4: {
        "before": "The free-gift page submits a hidden delivery-address change to Parcel. Your browser supplies the shop cookie, but that page has no shop token. bool(expected) only checks that the shop has a token, so the unwanted change is accepted.",
        "change": "The nonempty check rejects an absent token. compare_digest then requires the submitted value to match the expected one, using a comparison designed to avoid timing leaks from ordinary early-exit equality checks.",
        "after": "Parcel's normal delivery form still saves your chosen address. Claiming the gift now returns HTTP 403 and leaves the delivery address unchanged.",
        "limit": "The local pages have different ports, so they are cross-origin but same-site. SameSite=Lax does not stop this particular request. Tokens and origin checks complement cookie defenses; a script controlling the shop page could still read its form token.",
    },
    5: {
        "before": "The original check rejects future issue times but puts no limit on age. A validly signed token can therefore remain acceptable long after its intended lifetime.",
        "change": "now - issued_at computes age in seconds. Requiring that age to be between 0 and 60 rejects both future-issued and expired tokens. Signature validation still separately detects altered tokens.",
        "after": "A fresh demo token is accepted. The one-hour-old token is rejected even though its signature is valid.",
        "limit": "Expiration limits the acceptance window; it does not revoke a stolen token immediately. These demo tokens are separate from the site's real login session.",
    },
    6: {
        "before": "bool(tag) only checks that some tag was stored. Editing the log's content does not remove its old tag, so the original check misses the tampering.",
        "change": "log_tag(body) recomputes an HMAC over the current content using the server's secret key. compare_digest requires it to match the stored tag. Changing the amount produces a different expected tag, exposing the edit.",
        "after": "The modified amount is rejected. Creating a new original signed event still produces an accepted record.",
        "limit": "HMAC authenticates content; it does not encrypt it or detect deletion or rollback to an old valid record. An attacker with the signing key can create valid tags.",
    },
}


def mark_changes(lines, fragments):
    """Split source into escaped text segments; never inject source as HTML."""
    for line in lines:
        text = line["text"]
        matches = []
        for fragment in fragments:
            start = text.find(fragment)
            if start >= 0:
                matches.append((start, start + len(fragment)))
        parts, cursor = [], 0
        for start, end in sorted(matches):
            if start < cursor:
                continue
            parts.append({"text": text[cursor:start], "change": False})
            parts.append({"text": text[start:end], "change": True})
            cursor = end
        parts.append({"text": text[cursor:], "change": False})
        line["parts"] = parts
    return lines


def query_lines():
    source = Path(__file__).with_name("notes.py").read_text(encoding="utf-8")
    function = next(node for node in ast.parse(source).body
                    if isinstance(node, ast.FunctionDef) and node.name == "detail")
    query = next(node for node in function.body
                 if isinstance(node, ast.Assign)
                 and any(isinstance(target, ast.Name) and target.id == "note"
                         for target in node.targets))
    lines = source.splitlines()
    return mark_changes([{"number": n, "text": lines[n - 1]}
                         for n in range(query.lineno, query.end_lineno + 1)],
                        ["WHERE id = ?", "(note_id,)"])


@bp.get("/workspace/code")
@login_required
def code():
    return render_template("code.html", lines=query_lines(), code_heading="Fix the ownership check",
                           code_file="app/notes.py · detail()", code_instruction="Add the owner condition and bind g.user['id'].",
                           explanation=FIX_EXPLANATIONS[1],
                           back_url=url_for("notes.index"))


@bp.get("/labs/<int:chapter>/code")
@login_required
def chapter_code(chapter):
    if chapter in {4, 5, 6}:
        functions = {4: "demo_form_valid", 5: "demo_session_valid", 6: "demo_log_valid"}
        headings = {4: "Compare the submitted token", 5: "Enforce the maximum age", 6: "Verify the log's signature"}
        instructions = {4: "Require a nonempty token and compare it with expected using hmac.compare_digest().",
                        5: "Accept only 0 <= now - issued_at <= 60.",
                        6: "Compare tag with log_tag(body) using hmac.compare_digest()."}
        fragments = {4: ["bool(expected)"], 5: ["now >= issued_at"], 6: ["bool(tag)"]}
        endpoints = {4: "practice.csrf_demo", 5: "practice.session_demo", 6: "practice.log_demo"}
        raw = Path(__file__).with_name("practice.py").read_text(encoding="utf-8")
        function = next(node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef) and node.name == functions[chapter])
        source_lines = raw.splitlines()
        lines = mark_changes([{"number": n, "text": source_lines[n - 1]} for n in range(function.lineno, function.end_lineno + 1)
                              if not source_lines[n - 1].lstrip().startswith("#")], fragments[chapter])
        return render_template("code.html", lines=lines, code_heading=headings[chapter],
                               code_file=f"app/practice.py · {functions[chapter]}()",
                               explanation=FIX_EXPLANATIONS[chapter],
                               code_instruction=instructions[chapter], back_url=url_for(endpoints[chapter]))
    if chapter == 2:
        source = Path(__file__).with_name("chapters.py").read_text(encoding="utf-8")
        function = next(node for node in ast.parse(source).body
                        if isinstance(node, ast.FunctionDef) and node.name == "search")
        selected = [node for node in ast.walk(function) if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id in {"query", "rows"}
                            for target in node.targets)]
        numbers = sorted({number for node in selected for number in range(node.lineno, node.end_lineno + 1)})
        raw = source.splitlines()
        lines = mark_changes([{"number": n, "text": raw[n - 1]} for n in numbers],
                             ["{g.user['id']}", "{term}", "connection.execute(query)"])
        return render_template("code.html", lines=lines, code_heading="Keep input out of SQL syntax",
                               code_file="app/chapters.py · search()",
                               explanation=FIX_EXPLANATIONS[2],
                               code_instruction="Use placeholders for the owner ID and search pattern; pass both values to execute().",
                               back_url=url_for("chapters.search"))
    if chapter == 3:
        raw = Path(__file__).with_name("templates").joinpath("preview.html").read_text(encoding="utf-8").splitlines()
        lines = mark_changes([{"number": n, "text": text} for n, text in enumerate(raw, 1) if "message" in text], ["|safe"])
        return render_template("code.html", lines=lines, code_heading="Render messages as text",
                               code_file="app/templates/preview.html",
                               explanation=FIX_EXPLANATIONS[3],
                               code_instruction="Remove the |safe filter so Jinja escapes the message.",
                               back_url=url_for("chapters.board"))
    abort(404)
