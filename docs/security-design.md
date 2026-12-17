# Site defenses and deliberate lesson exceptions

The app stays bound to 127.0.0.1 and uses only fictional data. The intentionally vulnerable teaching handlers are preserved so the learner can repair them; they are not claims of a secure deployed website.

## Existing defenses

- Password hashing, signed session cookies, HttpOnly, SameSite=Lax.
- CSRF tokens on main-site POST actions, with token rotation on learner account changes and independent learner/lab sign-out.
- Escaped output outside the deliberate XSS preview.
- Content Security Policy, no-store responses, nosniff, frame-ancestor restrictions, request size limits, and debug disabled.

## Added defenses

- Login budget persisted in SQLite: 5 attempts per account and 20 per source IP over a fixed 60-second window. Successful login clears the account budget, while the IP budget remains. Checks are transactionally reserved to avoid parallel requests skipping the limit. Responses use HTTP 429 and Retry-After. Expired rows are removed. Keys are hashed, and unknown users run a dummy password hash check.
- Authenticated learner sessions expire after 30 minutes, enforced by timestamp as well as signed-cookie lifetime. Cookies do not refresh on every request. Learner logout removes learner identity while preserving the fictional lab role; already stolen signed cookies are not centrally revoked by logout.
- Only localhost, 127.0.0.1, and the IPv6 loopback hostname are accepted as HTTP hosts.
- Camera, microphone, and geolocation are disabled by Permissions-Policy.
- Shared message writes use bound SQL, CSRF protection, and a 1,000-character limit. Clear removes only the caller's messages.

The login budget is a small single-host teaching design, not a distributed rate-limiting service. Account throttling can temporarily inconvenience a legitimate user, and IP limits affect multiple users on one address. Alice and Bob are now button-selected fictional roles, not password-authenticated learner accounts.

## Separate learner identity and progress

- Learner registration and sign-in use a separate `learners.sqlite3` database with hashed passwords and bound SQL. There are no seeded learner accounts. Registration enforces a 3–32 character ASCII username and a 12–128 character password; the UI recommends a unique password. Login/registration use the existing rate budget with separate bucket prefixes.
- Signed sessions have independent `learner_id` and fictional `user_id` keys. Selecting Alice/Bob never sets `learner_id`. The 30-minute absolute authentication timestamp now applies to real learner identity. Switching lab roles leaves that identity intact.
- Account changes rotate CSRF tokens. Every lab-role selection and learner action remains a CSRF-protected POST. The progress JSON API accepts the CSRF header only with the validated signed session and takes learner identity from server state, never a submitted learner ID.
- Progress stores chapter position and furthest position per authenticated learner. Chapter/step bounds are validated. Progress is instructional state, not proof of a verified repair. Accounts see only their own progress.
- Account sign-out leaves the lab role; lab-role exit leaves the account. The exercise data is still shared fictional Alice/Bob data, while learner credentials and progress are separate. Lab fixture resets do not erase learner accounts.
- Guests retain browser-only progress. Real accounts load their server record, never another user's browser-local state. Old browser positions migrate only into guest state; they are not silently imported into an account.
- Saved progress is local-server persistence, not a hosted service. Password reset, email verification, centralized session revocation, and production deployment remain outside this implementation.

## Chapter boundaries

- Chapter 1 keeps its original ownership flaw until the learner patches it.
- Chapter 2 interpolates search input into SQL intentionally. It opens a separate fake-record database read-only, with no account table or access to Lab 1's records. The owner condition is present; the injection bypasses it.
- Chapter 3 deliberately uses `|safe` only in `preview.html`. The outer application remains escaped and keeps its strict script policy. The iframe uses `sandbox="allow-scripts"` without `allow-same-origin`. Its response adds CSP sandbox restrictions, default-src none, connect-src none, form-action none, and an inline-script exception limited to this child document. The exercise changes a label inside the preview. This is browser containment, not an operating-system sandbox or a guarantee against every navigation-based network channel.
- The redesigned message preview permits only its exact fixed stylesheet via a SHA-256 CSP style hash. It does not allow arbitrary inline styles or load fonts/resources from the sandbox. Main pages use self-hosted fonts and scripts under the existing self-only policy.
- Chapter 4 now uses a dedicated Parcel demo shop on loopback port 5001 and a standalone gift page on port 5000. A real HTML form posts a hidden fictional delivery-address change to the shop. Only the shop's deliberately incomplete address validator is vulnerable; main-site CSRF validation is never exempted. The gift page's CSP permits form submission only to the fixed local shop origin. Both pages disable scripts. The local origins are cross-origin but same-site, so Lax cookies do not prevent this particular flow. The shop has a distinct cookie name/path and derived signing key, does not read learner accounts, enables no CORS, and accepts only three fictional addresses. Cookies are not a port-based isolation boundary; different signing keys ensure a shop cookie cannot authenticate a learner. The reset endpoint always validates its token, independently of the learner's patch.
- Chapter 5 uses a signed demo token with a distinct serializer salt and owner binding. Only the practice age check is intentionally incomplete. Real login lifetime and authentication remain unchanged. A deliberately old signed fixture avoids waiting an hour.
- Chapter 6 stores a fictional event and HMAC tag per owner. Tampering changes only that event's body. The signing key is not displayed. The learner implements tag verification; single-record authentication does not detect deletion or rollback and assumes the signing key is protected.

Each lesson has its own source patch and behavioral verifier. Passing a `--baseline` check confirms a flaw exists; it never means the security property passed. The XSS verifier checks output, and execution must also be checked manually in a browser.

## Further ideas

For any future hosted version, first remove or separately isolate the vulnerable exercises, serve HTTPS, set Secure cookies, use deployment-specific secrets, and review the authentication/session design. Do not enable HTTPS-only cookie or HSTS settings blindly on the current plain-HTTP local development server.

References: [Flask security considerations](https://flask.palletsprojects.com/en/stable/web-security/), [Flask session configuration](https://flask.palletsprojects.com/en/stable/config/), and [OWASP authentication guidance](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html).
