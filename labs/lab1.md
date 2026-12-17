# Lab 01 — Who can access this record?

Use the interactive workbook beside the running app for the full guided version. This file also works with JavaScript disabled.

## 1. Observe

Choose Use Alice on the lab role page and open record 101 from the workspace. Open developer tools with F12 or Ctrl+Shift+I, choose Network, and reload. Select the page's document request. Record its method, URL path, and status code. GET asks for a resource; 200 means a successful response.

## 2. Predict

Before changing anything, write down what should happen if Alice requests a record owned by Bob. Which identity and object properties should the server compare?

## 3. Try

Change only the numeric record ID in this local app's URL. Observe the response and confirm the header still identifies Alice. Record expected versus actual behavior.

<details><summary>Hint 1</summary>The ID in the path selects the record. Hidden links do not prevent direct requests.</details>
<details><summary>Hint 2</summary>The seeded fixture includes record 102, owned by Bob. Stay logged in as Alice.</details>

Save a screenshot and actual response status. Use only the provided fictional local records.

## 4. Trace

Choose **View query to fix** in the workspace or Step 4. It shows only the actual query and parameters from `detail()` in `app/notes.py`, with line numbers. Check whether the WHERE clause enforces ownership.

Where does the handler use Alice's authenticated identity to decide whether she may read this record? Explain why parameterized SQL does not itself enforce ownership.

## 5. Repair

In VS Code, open the project folder, expand **app**, open **notes.py**, and find `detail()`. The in-app code view is read-only. Make a real code patch that requires both the record ID and authenticated owner identity to match. Use the server's `g.user` identity, keep SQL parameter binding, and reuse the existing 404 response for unavailable records. Refresh the teaching view to see the edited code; restart Python to run it.

<details><summary>Hint</summary>Combine conditions with AND. The table has an owner_id column. Bind values in the same order as their placeholders.</details>

Restart the Python server after editing. Save your diff; do not replace the fix with hidden UI links or unpredictable IDs.

## 6. Verify

Repeat the exact original request as Alice. Confirm it now returns 404 without Bob's content. Verify Alice can still read her own records and Bob can read his. A regular window and a private window give you separate sessions; ordinary tabs share cookies.

Run from the project directory:

```powershell
.\.venv\Scripts\python.exe -m checks.check_lab1
```

This must fail on the initial version and pass after a correct repair. It checks both allowed and denied behavior using temporary fixture data. Save the real output, including any unsuccessful repair attempts.

## 7. Reflect

Explain what the attacker controlled, which assumption failed, why login alone was insufficient, why random IDs would not replace permission checks, and what your patch still cannot protect against. Keep screenshots, the patch diff, check results, and actual time spent for your report.
