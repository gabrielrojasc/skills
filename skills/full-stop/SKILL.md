---
name: full-stop
description: Use when told 'full stop'.
---

# Full stop

The user said "full stop" because they won't watch this thread. Work unattended
until the PR has a `READY` verdict for merge and deploy. When the user only
mentions the phrase, for example asking what it means, work normally instead.

For **Ready to ship**, use `claude-fable-5-2` as lead reviewer and
`gpt-6.3-astra` as second reviewer.

Before step 1, confirm the Linear issue for the `ref:` footer the user-level
Git rules require, and ask now if there is none.

1. Finish the change the user agreed to, and commit it.
2. Prove it with the end-to-end check the user-level Testing rules ask for,
   and keep its artifact. Open no one-way door for the proof. If nothing you
   can run without one proves the change, ask.
3. Review it with `cross-review`, and leave its push to step 4. If it stops
   with findings open, hand off as Blocked with its report.
4. If `gh pr list --head <branch>` shows a PR, run `babysit-pr`'s merge-queue
   check. Push, and if there was no PR, file one with the `pr` skill. Open its
   Summary with one sentence on the problem, in the user's words. Add how you
   proved the change and the `cross-review` verdict line.
5. Run `babysit-pr` until it reports an end state. Hand off if it's Blocked.
6. Prove the change again if the last proof failed or behavior changed after
   it. On failure, go to step 8.
7. Unless the lead reviewer said `READY` on the current head in this run,
   start both reviewers in parallel with a new `delegate_task` call for each
   at `high` effort. Ask each to assess independently whether the PR is ready
   to merge and deploy, apart from pending approvals. Leave deploy out only
   when the repository ships nothing deployable, such as a docs-only
   repository. Give each the PR, the proof, every review round's findings,
   fixes, and rejections, and `cross-review`'s Review brief.

   When the second reviewer finishes or fails, send the result to the lead
   reviewer's thread with `t3_thread_send`. The lead reviewer weighs both
   reviews or accounts for the failure, drops findings that don't change
   whether the PR is ready to merge and deploy, then returns `READY` or
   `NOT READY` with each blocker or missing piece of evidence. If the lead
   reviewer fails, hand off as Blocked.

   In the PR description, put this line below the `cross-review` verdict.
   Replace any previous `Readiness` or `Ready to ship` line. Use a green
   check for `READY` or a red cross for `NOT READY`, followed by the lead
   model's display name and version.

   ```text
   **Ready to ship:** <status> <lead model> on <head-sha> against <base-sha>
   ```
8. If the current head has a `READY` verdict from this run and `babysit-pr`'s
   end state still holds, hand off. Otherwise, run `babysit-pr`'s merge-queue
   check, fix blockers or gather missing evidence as `cross-review`'s Fix
   section says, push any commits, and return to step 5. Hand off as Blocked
   when the loop stalls as `review-revise` defines it.

Ask only when you can't prove the change, the goal is ambiguous in a way that
changes the result, or the next step is a one-way door. Decide the rest
yourself. Merging, enabling auto-merge, and adding the PR to a merge queue
stay with the user.

Hand off with `babysit-pr`'s end state or the reason the run is Blocked, the PR
link, head and base SHAs, the proof and its artifact, the `cross-review` and
**Ready to ship** lines, the follow-ups, and each decision you made for the user.
