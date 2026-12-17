# Chapter 4 — The free gift trap

Start the project with `python run.py` using its virtual environment. It starts the main lab on **127.0.0.1:5000** and the separate **Parcel demo shop on 127.0.0.1:5001**. Open `/labs/4` on the main lab and choose a fictional lab role.

1. **Set up your delivery.** Choose **Open demo shop**. In Parcel, select the campus address and save it normally. Keep the shop signed in. The legitimate form automatically includes a hidden shop token.
2. **Claim the free gift.** Return to the lab, choose **Visit the gift page**, then **Claim my free mug**. The offer actually submits a hidden address change to **99 Parcel Depot**. The browser supplies the shop's session cookie; the form does not include its token. The vulnerable shop accepts the unwanted change.
3. **Inspect what happened.** In F12 Network, inspect the form payload and destination URL. You submitted an address, not a gift claim. The two pages have different origins because their ports differ. They are still the same site, so SameSite=Lax does not stop this local request. Do not put cookie values in screenshots or reports.
4. **Fix the check.** Choose **View the check to fix**. In `app/practice.py`, change `demo_form_valid()` to require a nonempty token and compare it against the expected value using `hmac.compare_digest()`. Restart `run.py`, which restarts both servers.
5. **Repeat the story.** Reset the shop to its home address, or save the campus address normally. Claim the gift again. Expect **HTTP 403** with the address unchanged. Verify the real delivery form still saves. Run `.venv\Scripts\python.exe -m checks.check_lab4`.

## Boundaries

All orders and addresses are fictional; the form accepts only the exercise's three fixed addresses. The shop has a separate cookie name, cookie path, and derived signing key. It never reads the learner database and its cookie cannot sign into the main site. Cookies are not generally isolated by port; different names and signing keys are important here. The real learner account's CSRF checks stay enabled.

The only main-site CSP exception is the standalone gift page's permission to submit a form to the fixed local shop origin. It has no scripts or arbitrary target URL input. The shop does not enable CORS. Cross-origin form submissions can still occur without permission for the initiating page to read the response.

The command-line verifier checks request/response behavior, not browser cookie policy or page appearance. Capture the actual browser flow as your evidence. `--baseline` confirms the deliberate flaw and is not a security pass. Origin validation and SameSite cookies are additional defenses; do not remove the token check after adding them.

References: [MDN: Site and origin](https://developer.mozilla.org/en-US/docs/Glossary/Site), [MDN: cross-origin forms and CORS](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS), [MDN: CSRF](https://developer.mozilla.org/en-US/docs/Web/Security/Attacks/CSRF).
